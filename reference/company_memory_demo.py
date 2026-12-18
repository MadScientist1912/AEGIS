"""Single-tenant synthetic memory and forecast demo. Run with Python 3.11+."""
import json
import sqlite3
import tempfile
from fractions import Fraction
from pathlib import Path

DDL = """
CREATE TABLE IF NOT EXISTS revisions (
    item TEXT, version INTEGER, available INTEGER, stored INTEGER,
    body TEXT, PRIMARY KEY(item,version));
CREATE TABLE IF NOT EXISTS policy (
    item TEXT PRIMARY KEY, desks TEXT, training INTEGER, deleted INTEGER);
CREATE TABLE IF NOT EXISTS cursor_state (slot INTEGER PRIMARY KEY, seq INTEGER);
"""
# Integer times denote successive fixture instants. One ordered connector event stream.
def apply(db, seq, op, item, *, available=None, stored=None, body=None, desks=(), training=False):
    with db:
        last = db.execute("SELECT seq FROM cursor_state WHERE slot=1").fetchone()
        cursor = last[0] if last else 0
        if seq <= cursor:
            return
        if seq != cursor + 1:
            raise ValueError("Gap in connector events")
        if op == "upsert":
            if available is None or stored is None or stored < available or not body:
                raise ValueError("Invalid synthetic revision")
            db.execute("INSERT INTO revisions VALUES(?,?,?,?,?)", (item,seq,available,stored,body))
        elif op == "delete":
            db.execute("DELETE FROM revisions WHERE item=?", (item,))
            desks, training = (), False
        elif op != "acl":
            raise ValueError("Unknown event")
        db.execute("INSERT OR REPLACE INTO policy VALUES(?,?,?,?)",
                   (item,json.dumps(list(desks)),int(training),int(op=="delete")))
        db.execute("INSERT OR REPLACE INTO cursor_state VALUES(1,?)",(seq,))


def evidence(db, item, desk, cutoff, mode):
    if mode not in {"source_as_of","system_as_of"}:
        raise ValueError("Unknown mode")
    row = db.execute("SELECT desks,deleted FROM policy WHERE item=?", (item,)).fetchone()
    if row is None or row[1] or desk not in json.loads(row[0]):
        return None
    # Numeric event sequences break ties between revisions of the same fixture item.
    return db.execute("""SELECT version,body FROM revisions WHERE item=? AND available<=?
        AND (?='source_as_of' OR stored<=?) ORDER BY available DESC,version DESC LIMIT 1""",
                      (item,cutoff,mode,cutoff)).fetchone()


def fit_candidate(db, rows, cutoff):
    # Each row is a frozen point-in-time feature and a subsequently received outcome.
    # Only vetted non-sensitive fixture rows are used. One model scope: the Rates desk.
    selected = []
    for sample, source, signal_at, feature_known, label_known, x, y in rows:
        policy = db.execute("SELECT desks,training,deleted FROM policy WHERE item=?",(source,)).fetchone()
        if (policy and "Rates" in json.loads(policy[0]) and policy[1] and not policy[2]
                and feature_known <= signal_at < label_known <= cutoff):
            selected.append((sample,x,y))
    if len(selected)<2:
        raise ValueError("Insufficient matured examples")
    xs=[Fraction(x) for _,x,_ in selected]
    ys=[Fraction(y) for _,_,y in selected]
    mx,my=sum(xs)/len(xs),sum(ys)/len(ys)
    variance=sum((x-mx)**2 for x in xs)
    if not variance:
        raise ValueError("Insufficient feature variation")
    slope=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/variance
    return {"inputs":[name for name,_,_ in selected],"slope":str(slope),"intercept":str(my-slope*mx)}


def demo(root):
    path=root/"memory.sqlite"
    db=sqlite3.connect(path)
    db.executescript(DDL)
    apply(db,1,"upsert","P",available=1,stored=10,body="Hedge policy limit 100 units",desks=["Rates"])
    apply(db,2,"upsert","M",available=2,stored=10,body="Permitted market training series",desks=["Rates"],training=True)
    assert evidence(db,"P","Rates",5,"source_as_of")== (1,"Hedge policy limit 100 units")
    assert evidence(db,"P","Rates",5,"system_as_of") is None
    assert evidence(db,"P","Credit",12,"system_as_of") is None
    apply(db,3,"upsert","P",available=11,stored=12,body="Hedge policy limit 80 units",desks=["Rates"])
    apply(db,3,"upsert","P",available=11,stored=12,body="Hedge policy limit 80 units",desks=["Rates"])
    db.close()
    db=sqlite3.connect(path)
    assert db.execute("SELECT COUNT(*) FROM revisions WHERE item='P'").fetchone()[0]==2
    before=evidence(db,"P","Rates",11,"system_as_of")
    after=evidence(db,"P","Rates",12,"system_as_of")
    assert before[0]==1 and after[0]==3
    # Historic snapshots were subsequently imported with their feature availability attested.
    rows=[("historical-1","M",3,3,5,1,2),("historical-2","M",6,6,8,2,4),
          ("forward-1","M",12,12,16,3,9),("restricted-internal","P",12,12,16,4,12),
          ("late-feature","M",10,13,16,5,25)]
    prior=fit_candidate(db,rows,12)
    later=fit_candidate(db,rows,16)
    assert prior["inputs"]==["historical-1","historical-2"] and prior["slope"]=="2"
    assert later["inputs"]==["historical-1","historical-2","forward-1"] and later["slope"]=="7/2"
    apply(db,4,"acl","P",desks=["Legal"])
    assert evidence(db,"P","Rates",11,"system_as_of") is None
    assert evidence(db,"P","Legal",12,"system_as_of")==after
    apply(db,5,"delete","P")
    assert evidence(db,"P","Legal",12,"system_as_of") is None
    assert db.execute("SELECT COUNT(*) FROM revisions WHERE item='P'").fetchone()[0]==0
    try:
        apply(db,7,"acl","M",desks=["Rates"])
    except ValueError:
        pass
    else:
        raise AssertionError("Skipped connector event was accepted")
    assert db.execute("SELECT seq FROM cursor_state").fetchone()[0]==5
    apply(db,6,"upsert","B",available=17,stored=17,body="Reviewed bank-owned execution cost measurements",
          desks=["Rates"],training=True)
    # A new forward example pairs the frozen market feature with a reviewed bank outcome.
    rows.append(("approved-bank-outcome","B",18,18,20,4,10))
    with_bank=fit_candidate(db,rows,20)
    assert with_bank["inputs"][-1]=="approved-bank-outcome"
    apply(db,7,"acl","B",desks=["Rates"],training=False)
    assert evidence(db,"B","Rates",20,"system_as_of") is not None
    assert fit_candidate(db,rows,20)==later
    db.close()
    print(json.dumps({"synthetic":True,"prior_policy_version":before[0],"revised_policy_version":after[0],
                      "historical_fit":prior,"candidate_after_outcome":later,
                      "candidate_including_permitted_bank_example":with_bank,"model_promotion":"none","revocation_and_delete":"passed"},indent=2))


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as directory:
        demo(Path(directory))
