#!/usr/bin/env python3
"""Special local decisions, read-only remote evidence, history isolation."""
from pathlib import Path
import shutil,subprocess,tempfile,sqlite3
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for path in (root/"model").glob("*.ets"):
        shutil.copyfile(path,work/(path.stem+".ts"))
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","SpecialWatchOwner.ts","HistoryOwner.ts","AnnouncementOwner.ts"],cwd=work,check=True)
    (work/"test.cjs").write_text("""
const a=require('node:assert/strict');
const {SpecialWatchOwner,specialDecision,validSpecialDecision}=require('./SpecialWatchOwner');
const {HistoryOwner}=require('./HistoryOwner');
const {AnnouncementOwner,announcementDisposition}=require('./AnnouncementOwner');
const now=Date.parse('2026-11-01T09:00:00Z');
const media={id:'show:1',title:'One',kind:'show',year:2020,watched:false};
const ep=(id)=>({id,season:0,number:id,title:'Special '+id,firstAired:'2020-01-01T00:00:00Z',overview:'',images:[]});
const row=id=>specialDecision(media,ep(id),true,now-1000,now);
a(!specialDecision(media,{...ep(1),season:1},true,now,now));
a(!specialDecision(media,{...ep(1),firstAired:''},true,now,now));
a(!specialDecision(media,{...ep(1),firstAired:'2099-01-01'},true,now,now));
a(!specialDecision(media,ep(1),true,now+1,now));
for(const n of [393,10000]){
 const o=new SpecialWatchOwner(),rows=Array.from({length:n},(_,i)=>row(i+1)),episodes=Array.from({length:n},(_,i)=>ep(i+1));
 o.activate('A');a(o.replace('A',rows));const initial=o.snapshot();a.equal(initial.count,n);a.equal(o.computations(),n);
 const remote=new Map([[1,{id:1,watchedAt:now-2000,plays:3}]]);
 for(let i=0;i<200;i++){
  const id=i%n+1, before=o.snapshot(), visits=o.computations();
  a(!o.patch('B',row(id)));a.strictEqual(o.snapshot(),before);
  const off=specialDecision(media,ep(id),false,now,now);a(o.patch('A',off));
  a.equal(o.computations(),visits+1);a.equal(o.history('A').length,n-1);
  a(!o.view('A',media.id,episodes,remote).has(id));
  a(o.localDecision('A',media.id,id,id));
  const on=specialDecision(media,ep(id),true,now-500,now);a(o.patch('A',on));
  a.equal(o.computations(),visits+2);a.equal(o.view('A',media.id,[ep(id)],remote).get(id).watchedAt,now-500);
  a(!o.patch('A',on));a.equal(o.history('B').length,0);
 }
 const history=new HistoryOwner();history.update('A',[]);history.setSpecials('A',o.history('A'));
 a.equal(history.rows('all','',now,r=>r.media.title,r=>r.title).filter(r=>r.episode).length,n);
 history.update('B',[]);a.equal(history.rows('all','',now,r=>r.media.title,r=>r.title).length,0);
 o.activate('B');a.equal(o.history('B').length,0);a(!o.replace('A',rows));a.equal(initial.count,n);
}
a.equal(announcementDisposition(false,'',false),'defer');a.equal(announcementDisposition(true,'',false),'defer');a.equal(announcementDisposition(false,'',true),'cancel');a.equal(announcementDisposition(true,'A',false),'reconcile');
for(const delay of [-12,-6,-3,-1,0,1,3,6,12,24]){
 const air=now+24*3600000, raw=air+delay*3600000, at=raw+60000;
 const input={media,title:'One',tracked:true,queued:false,held:false,hidden:false,release:'',watchedIds:[],full:{media,status:'returning series',fetchedAt:now,seasons:[{number:1,firstAired:'',episodes:[{id:1,season:1,number:1,title:'Ep',firstAired:new Date(air).toISOString()}]}]}};
 const o=new AnnouncementOwner(),opts={episodes:true,movies:false,delay};
 const first=o.update('A',opts,[input],now);a.equal(first.rows[0].at,at);
 a.strictEqual(o.update('A',opts,[input],raw+30000),first);
 const cold=new AnnouncementOwner();a.equal(cold.update('A',opts,[input],raw+30000).rows[0].at,at);
 a.equal(o.update('A',opts,[input],at).rows.length,0);
}
console.log('Build117: 393/10000 x 200 special decisions, ID patches, account fences, history isolation, notification delivery window passed');
""",encoding="utf-8")
    subprocess.run(["node","test.cjs"],cwd=work,check=True)
native=(root/"data/SpecialWatchStore.ets").read_text()
page=(root/"pages/Index.ets").read_text()
service=(root/"data/AnnouncementService.ets").read_text()
assert "PRIMARY KEY(scope,show_id,episode_id)" in native
assert "episode_event" not in native and "Trakt" not in native
assert "await store.write(scope,row)" in page and "this.specialOwner.patch(scope,row)" in page
assert "this.specialOwner.history(account)" in page and "this.specialOwner.localDecision(" in page
assert "this.localSeason===0) { return; }" in page and "this.markSpecialPage(item,id,watched)" in page
assert "this.deferAnnouncements();return;" in page and "this.clearCloud(); this.suspendAnnouncements();" in page
assert "this.pending=false" in service and "if(this.deferred){return;}" in service
assert "if(this.selectedRow){this.detailContent(this.selectedRow)}" in (root/"pages/DetailEpisodeList.ets").read_text()
db=sqlite3.connect(":memory:")
db.execute("CREATE TABLE special_watch(scope TEXT NOT NULL,show_id TEXT NOT NULL,episode_id INTEGER NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(scope,show_id,episode_id))")
for scope in ("A","B"): db.execute("INSERT OR REPLACE INTO special_watch VALUES(?,?,?,?)",(scope,"show:1",1,scope))
db.execute("INSERT OR REPLACE INTO special_watch VALUES('A','show:1',1,'updated')")
assert db.execute("SELECT payload FROM special_watch WHERE scope='B'").fetchone()==("B",)
print("Build117: local SQLite identity isolation, source fences, detail overlay and native reminder defer contracts (host)")
