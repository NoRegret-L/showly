#!/usr/bin/env python3
from pathlib import Path
import shutil,subprocess,tempfile,sqlite3,json
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    w=Path(tmp)
    for name in ("Media","MediaState","ThreeWay","TitleQuickState","MediaInputVersion"):
        shutil.copyfile(root/"model"/(name+".ets"),w/(name+".ts"))
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","MediaInputVersion.ts","TitleQuickState.ts"],cwd=w,check=True)
    (w/"test.cjs").write_text("""
const a=require('node:assert/strict'),{MediaInputVersion}=require('./MediaInputVersion'),{titleEdit}=require('./TitleQuickState');
const item={id:'show:123',kind:'show',title:'Harry Potter',year:2026,watched:false};
for(let i=0;i<100;i++){
 const state=new MediaInputVersion(),old=state.version();
 const follow=titleEdit([],item,'follow','yes');
 a.equal(follow.records[0].followState,'yes');a.equal(follow.records[0].watchlistState,'no');
 const queue=titleEdit(follow.records,item,'watchlist','yes');
 a.equal(queue.records[0].followState,'no');a.equal(queue.records[0].watchlistState,'yes');
 state.replace(follow.records);const prior=state.version();
 state.rebuild(queue.records);a.notEqual(state.version(),prior);a.notEqual(state.version(),old);
 a.equal(state.recordsById().get(item.id).watchlistState,'yes');
 a.equal(state.projectionOrderChanged(),true);a.equal(state.libraryOrderChanged(),true);
 state.acknowledgeProjection(prior);a.equal(state.projectionOrderChanged(),true);
 state.rebuild([]);a.equal(state.recordsById().size,0);a.equal(state.projectionOrderChanged(),true);
}
for(const size of [393,10000]){
 const state=new MediaInputVersion();
 let rows=Array.from({length:size},(_,i)=>({media:{id:'show:'+(i+1),kind:'show',title:'Show '+i,year:2026,watched:false},movieState:'unknown',watchlistState:'unknown'}));
 state.replace(rows);state.acknowledgeProjection(state.version());state.acknowledgeLibrary(state.version());
 for(let i=0;i<100;i++){
   const target=rows[i].media, old=state.version();
   const follow=titleEdit(rows,target,'follow','yes');
   const verified=JSON.parse(JSON.stringify(follow.records));
   a.equal(state.replaceVerifiedEdit(old,follow.records,verified,[target.id]),true);
   a.equal(state.serializedRecords(),1);a.deepEqual(state.libraryChangedIds(),[target.id]);a.deepEqual(state.projectionChangedIds(),[target.id]);
   a.equal(state.recordsById().get(target.id).followState,'yes');
   state.acknowledgeLibrary(old);a.deepEqual(state.libraryChangedIds(),[target.id]);
   state.acknowledgeLibrary(state.version());state.acknowledgeProjection(state.version());
   rows=verified;
   const queue=titleEdit(rows,target,'watchlist','yes'), revision=state.version(), next=JSON.parse(JSON.stringify(queue.records));
   a.equal(state.replaceVerifiedEdit(revision,queue.records,next,[target.id]),true);
   a.equal(state.serializedRecords(),1);a.deepEqual(state.libraryChangedIds(),[target.id]);
   a.equal(state.recordsById().get(target.id).followState,'no');a.equal(state.recordsById().get(target.id).watchlistState,'yes');
   state.acknowledgeLibrary(state.version());state.acknowledgeProjection(state.version());rows=next;
 }
 a.equal(state.recordsById().size,size);
 console.log(size+' titles: 100 follow/queue cycles, one serialized target per verified edit');
}
console.log('100 upcoming-show follow/watchlist and read-only publication recovery cycles passed');
""")
    subprocess.run(["node","test.cjs"],cwd=w,check=True)
    db=sqlite3.connect(w/"media.db")
    db.execute("CREATE TABLE media_snapshot(slot INTEGER PRIMARY KEY,payload TEXT)")
    db.execute("CREATE TABLE title_intent(account_uuid TEXT,media_id TEXT,value TEXT,PRIMARY KEY(account_uuid,media_id))")
    db.execute("INSERT INTO media_snapshot VALUES(1,'original')");db.commit()
    for stage in ("intent","snapshot","readback","commit"):
        try:
            with db:
                db.execute("INSERT INTO title_intent VALUES('A','show:123','yes')")
                if stage=="intent":raise RuntimeError(stage)
                db.execute("UPDATE media_snapshot SET payload='new' WHERE slot=1")
                if stage in ("snapshot","readback","commit"):raise RuntimeError(stage)
        except RuntimeError:pass
        assert db.execute("SELECT payload FROM media_snapshot").fetchone()==("original",)
        assert db.execute("SELECT COUNT(*) FROM title_intent").fetchone()==(0,)
    with db:
        db.execute("INSERT INTO title_intent VALUES('A','show:123','yes')")
        db.execute("UPDATE media_snapshot SET payload='new' WHERE slot=1")
        assert db.execute("SELECT payload FROM media_snapshot").fetchone()==("new",)
    db.close()
    db=sqlite3.connect(w/"media.db")
    assert db.execute("SELECT payload FROM media_snapshot").fetchone()==("new",)
    assert db.execute("SELECT COUNT(*) FROM title_intent WHERE account_uuid='B'").fetchone()==(0,)
    db.close()
store=(root/"data/MediaStore.ets").read_text()
body=store.split("  async saveTitleEdit(",1)[1].split("  async finishTitleIntent(",1)[0]
assert body.index("await this.db.createTransaction()")<body.index("await tx.execute")<body.index("await tx.commit()")
assert "await tx.querySql" in body and "await tx.rollback()" in body and "await this.save(" not in body
page=(root/"pages/Index.ets").read_text()
save=page.split("  private async persistMedia(",1)[1].split("  private async recoverLocalMedia(",1)[0]
assert save.index("stage='storage'")<save.index("committed=true;stage='presentation'")<save.index("this.publishMediaRecords")
assert "if(stage==='preflight')" in save and "trySyncLease" in save
recover=page.split("  private async recoverLocalMedia(",1)[1].split("  private async save(next",1)[0]
assert "await store.load()" in recover and "await store.save" not in recover and "this.mediaInput.rebuild(records)" in recover
assert "重新核对本机收藏" in (root/"pages/TitleMembershipActions.ets").read_text()
assert "this.mediaRecoveryView()" in page and "this.canChangeTitle(item)" in page
assert "@State items:" not in page and "this.mediaInput.recordsById().get(item.id)" in page
assert "this.indexedLibraryRows(Array.from(editIds))" in page
print("Atomic intent/snapshot rollback, identity isolation and recovery wiring passed; host simulation, not device RDB proof")
