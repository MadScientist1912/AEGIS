"""Read-only broker data adapters. No order endpoints, PINs, TOTP seeds or generic proxy."""
import json
import os
from uuid import NAMESPACE_URL, uuid4, uuid5

import httpx

from .brain import require
from .memory import source_allowed
from .store import DomainError, now

IDS={name:str(uuid5(NAMESPACE_URL,"aegis/read-only/"+name)) for name in ["angelone","trading212"]}
ENV={"angelone":["AEGIS_ANGEL_API_KEY","AEGIS_ANGEL_JWT","AEGIS_ANGEL_LOCAL_IP","AEGIS_ANGEL_PUBLIC_IP","AEGIS_ANGEL_MAC"],
     "trading212":["AEGIS_T212_API_KEY","AEGIS_T212_API_SECRET"]}


def angel_base():
    base=os.getenv("AEGIS_ANGEL_API_BASE","https://apiconnect-v2.angelone.in").rstrip("/")
    if base not in {"https://apiconnect.angelone.in","https://apiconnect-v2.angelone.in"}:
        raise DomainError("INVALID_PROVIDER_HOST","Select an official Angel One API host")
    return base


def initialize(tx):
    for provider,id in IDS.items():
        if not tx.get("source",id,False):
            tx.put("source",dict(id=id,source_id=id,slug=provider+"_read_only",description=provider+" account data · read-only adapter",
                version=1,status="configuration_required",transport="read_only_api",dataset_scope="Not configured",
                permissions={k:False for k in ["storage","analysis","display","model_processing","export","redistribution"]},
                secret_environment_variables=ENV[provider],permission_status="account_and_use_rights_required"))


def status(tx):
    initialize(tx)
    return [dict(id=p,source_id=id,name="Angel One SmartAPI" if p=="angelone" else "Trading 212",
        missing_configuration=[v for v in ENV[p] if not os.getenv(v)],
        rights_configured=all(source_allowed(tx,id,u) for u in ["storage","analysis","display"]),
        capability="Authenticated v2 quote snapshots and candle retrieval; session/freshness validation pending" if p=="angelone" else "Instrument catalogue; no intraday candle/quote route implemented",
        environment=os.getenv("AEGIS_T212_ENV","demo") if p=="trading212" else "Angel One market data",
        writes_enabled=False,last_capture=tx.get("broker_data_state",p,False)) for p,id in IDS.items()]


def request(provider, operation, payload=None):
    if provider not in IDS:raise DomainError("UNKNOWN_PROVIDER","Choose Angel One or Trading 212")
    if any(not os.getenv(k) for k in ENV[provider]):
        raise DomainError("BROKER_DATA_UNCONFIGURED","Configure the local environment fields listed on the day-trading setup page",409)
    if provider=="trading212":
        if operation!="instruments":raise DomainError("UNSUPPORTED_DATA_ROUTE","Trading 212 adapter supports instrument metadata only")
        env=os.getenv("AEGIS_T212_ENV","demo")
        if env not in {"demo","live"}:raise DomainError("INVALID_PROVIDER_ENV","Select demo or live explicitly")
        method,url="GET",f"https://{env}.trading212.com/api/v0/equity/metadata/instruments"
        auth=httpx.BasicAuth(os.environ[ENV[provider][0]],os.environ[ENV[provider][1]])
        headers={"Accept":"application/json"}
    else:
        routes={"candles":"/rest/secure/angelbroking/historical/v1/getCandleData","quotes":"/rest/secure/angelbroking/market/v1/quote/"}
        if operation not in routes:raise DomainError("UNSUPPORTED_DATA_ROUTE","Angel One adapter supports quotes and candle retrieval only")
        method,url="POST",angel_base()+routes[operation]
        auth=None
        headers={"Authorization":"Bearer "+os.environ["AEGIS_ANGEL_JWT"],"X-PrivateKey":os.environ["AEGIS_ANGEL_API_KEY"],
            "X-ClientLocalIP":os.environ["AEGIS_ANGEL_LOCAL_IP"],"X-ClientPublicIP":os.environ["AEGIS_ANGEL_PUBLIC_IP"],
            "X-MACAddress":os.environ["AEGIS_ANGEL_MAC"],"X-UserType":"USER","X-SourceID":"WEB","Accept":"application/json"}
    # No provider errors or headers are echoed: they can contain sensitive request/session details.
    try:
        with httpx.Client(timeout=30,trust_env=False,follow_redirects=False) as client:
            with client.stream(method,url,json=payload if method=="POST" else None,headers=headers,auth=auth) as response:
                if response.status_code!=200:raise DomainError("PROVIDER_DATA_REJECTED","Provider rejected read-only data request; check permissions, session and rate limits",502)
                raw=bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw)>8_000_000:raise DomainError("PROVIDER_RESPONSE_SIZE","Response exceeds the 8 MB capture limit")
        result=json.loads(raw.decode("utf-8"),parse_float=str)
        if provider=="angelone" and (not isinstance(result,dict) or not result.get("status")):
            raise DomainError("PROVIDER_SESSION_REJECTED","Angel One session or data request was rejected; renew the local token",502)
        if provider=="trading212" and not isinstance(result,list):raise ValueError()
        return result
    except DomainError:raise
    except (httpx.HTTPError,ValueError):
        raise DomainError("PROVIDER_DATA_UNAVAILABLE","Read-only provider data is unavailable or malformed",502) from None


def capture(store,workspace,provider,operation,payload=None):
    if provider not in IDS:raise DomainError("UNKNOWN_PROVIDER","Unknown read-only provider")
    with store.transaction(workspace) as tx:
        initialize(tx);require(tx,IDS[provider],["storage","analysis","display"])
        prior=tx.get("broker_data_attempt",provider,False)
        from .policy import instant
        if prior and (instant(now())-instant(prior["at"])).total_seconds()<60:
            raise DomainError("PROVIDER_COOLDOWN","Wait sixty seconds before another provider request",429)
        tx.put("broker_data_attempt",dict(id=provider,at=now(),operation=operation))
    result=request(provider,operation,payload)
    with store.transaction(workspace) as tx:
        require(tx,IDS[provider],["storage","analysis","display"])
        if operation=="quotes":
            data=result.get("data")
            if not isinstance(data,dict) or not isinstance(data.get("fetched"),list) or not isinstance(data.get("unfetched",[]),list):
                raise DomainError("PROVIDER_QUOTE_SCHEMA","Quote response does not match the fetched/unfetched contract",502)
        row=dict(id=str(uuid4()),provider=provider,source_id=IDS[provider],operation=operation,received_at=now(),
            request=payload or {},data=result,mode={"instruments":"metadata_only","quotes":"quote_snapshot_native_currency","candles":"historical_candles_native_currency"}[operation])
        tx.put("broker_data_capture",row,immutable=True)
        summary=dict(id=provider,capture_id=row["id"],operation=operation,received_at=row["received_at"],
            items=len(result["data"]["fetched"]) if operation=="quotes" else len(result) if isinstance(result,list) else len(result.get("data") or []),
            unfetched=len(result["data"].get("unfetched",[])) if operation=="quotes" else 0,live_feed_verified=False)
        tx.put("broker_data_state",summary)
        tx.audit("ReadOnlyBrokerDataCaptured",dict(provider=provider,capture_id=row["id"],operation=operation))
        return summary
