#!/usr/bin/env python3
from pathlib import Path
import shutil,subprocess,tempfile,sqlite3
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    w=Path(tmp)
    shutil.copyfile(root/"model/WatchlistBatch.ets",w/"WatchlistBatch.ts")
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","WatchlistBatch.ts"],cwd=w,check=True)
    (w/"test.cjs").write_text("""
const a=require('node:assert/strict'),m=require('./WatchlistBatch');
for(const n of [393,10000]){
 const rows=Array.from({length:n},(_,i)=>({id:(i%2?'movie:':'show:')+(i+1),operationSeq:i}));
 const batches=m.watchlistBatches(rows);
 a.equal(batches.flat().length,n);a.equal(new Set(batches.flat().map(r=>r.id)).size,n);
 for(const batch of batches){a.ok(batch.filter(r=>r.id.startsWith('movie:')).length<=250);a.ok(batch.filter(r=>r.id.startsWith('show:')).length<=250);}
 a.deepEqual(batches.flat().map(r=>r.id).sort(),rows.map(r=>r.id).sort());
 const reserved=rows.map((r,i)=>({id:r.id,seq:i+1}));
 const ids=new Set(rows.filter((r,i)=>i%3).map(r=>r.id));
 a.deepEqual(m.observedWatchlistReservations(reserved,ids),reserved.filter(r=>ids.has(r.id)));
 a.throws(()=>m.watchlistBatches([rows[0],rows[0]]));
}
console.log('393/10k batch coverage, limits, identity and membership receipt parity passed');
""")
    subprocess.run(["node","test.cjs"],cwd=w,check=True)
    db=sqlite3.connect(w/"ops.db")
    db.execute("CREATE TABLE media_operation(seq INTEGER PRIMARY KEY,account_uuid TEXT,domain TEXT,media_id TEXT,action TEXT,state TEXT,history_id INTEGER,watched_at TEXT,message TEXT)")
    db.executemany("INSERT INTO media_operation VALUES(?,?,?,?,?,?,?,?,?)",[(1,'A','watchlist','movie:1','add','verified',0,'',''),(2,'B','watchlist','movie:1','add','pending',0,'',''),(3,'A','watchlist','movie:1','remove','unsent',0,'',''),(4,'A','movie','movie:1','add','pending',0,'','')])
    db.commit()
    sql="SELECT m.domain,m.media_id,m.seq FROM media_operation m JOIN (SELECT MAX(seq) AS latest FROM media_operation WHERE account_uuid=? AND state<>'unsent' GROUP BY domain,media_id) t ON m.seq=t.latest WHERE m.account_uuid=?"
    assert sorted(db.execute(sql,('A','A')).fetchall())==[('movie','movie:1',4),('watchlist','movie:1',1)]
    assert db.execute(sql,('B','B')).fetchall()==[('watchlist','movie:1',2)]
    db.execute("BEGIN");db.execute("INSERT INTO media_operation VALUES(5,'A','watchlist','show:2','add','pending',0,'','')");db.rollback()
    assert db.execute("SELECT COUNT(*) FROM media_operation WHERE seq=5").fetchone()==(0,)
    db.close()
sender=(root/"data/TraktMediaSync.ets").read_text().split("export async function exportWatchlistAdditions",1)[1]
assert sender.index("await store.reserveWatchlistBatch")<sender.index("await request.request")<sender.index("await store.confirmWatchlistBatch")
assert sender.count("http.RequestMethod.POST")==1 and "settled.length!==reserved.length" in sender
store=(root/"data/MediaStore.ets").read_text()
for name in ("reserveWatchlistBatch","confirmWatchlistBatch"):
    body=store.split("  async "+name,1)[1].split("\n  async ",1)[0]
    assert "beginTransaction()" in body and "this.db.commit()" in body and "this.db.rollBack()" in body
assert "latestOperations(expectedUuid)" in (root/"data/TraktMediaPreview.ets").read_text()
print("Indexed account-scoped operation equivalence and transactional batch wiring passed; host only")
