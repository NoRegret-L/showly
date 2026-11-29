#!/usr/bin/env python3
"""Build120 production history model and read-only wiring regression."""
from pathlib import Path
import shutil, subprocess, tempfile
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for path in (root/"model").glob("*.ets"):
        shutil.copyfile(path,work/(path.stem+".ts"))
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","HistoryReadModel.ts","HistoryOwner.ts","PersonalLibrary.ts"],cwd=work,check=True)
    (work/"test.cjs").write_text("""
const a=require('node:assert/strict');
const {HistoryReadIndex,readHistorySource}=require('./HistoryReadModel');
const {HistoryOwner}=require('./HistoryOwner');
const {buildPersonalLibrary,hasTrackingEvidence}=require('./PersonalLibrary');
const now=Date.parse('2026-11-01T09:00:00Z');
const media=id=>({id:'show:'+id,kind:'show',title:'Title '+id,year:2025,watched:false});
const input=(id,at=now-1000)=>({media:media(id),localEpisodes:[{id,season:1,number:1,title:'Episode '+id}],localIds:[id],cloudActive:false,decisions:[{episodeId:id,seq:1,watched:true}],timed:[{episodeId:id,seq:1,watched:true,changedAt:at}],checkpoints:[],common:[]});
const local=input(1);
a.equal(readHistorySource(local).row.source.episodes[0].watchedAt,now-1000);
a.equal(readHistorySource({...local,timed:[]}).incomplete,true);
a.equal(readHistorySource({...local,cloudActive:true,remote:{id:'show:1',title:'Title 1',watchedEpisodes:1,updatedAt:'',positions:[{season:2,number:1,plays:1,lastWatchedAt:new Date(now).toISOString()}]}}).incomplete,true);
const remote={id:'show:1',title:'Title 1',watchedEpisodes:1,updatedAt:'',positions:[{season:1,number:1,plays:1,lastWatchedAt:new Date(now-5000).toISOString()}]};
a.equal(readHistorySource({...local,cloudActive:true,remote,decisions:[],timed:[]}).row.source.episodes[0].watchedAt,now-5000);
const members=(follow,queued)=>buildPersonalLibrary([{media:media(1),movieState:'unknown',watchlistState:queued?'yes':'no',followState:follow?'yes':'no'}],[],[],[],[{media:media(1),watchedEpisodes:1}]).filter(r=>r.queued||hasTrackingEvidence(r));
a.equal(members(true,false).length,1);a.equal(members(false,true).length,1);a.equal(members(false,false).length,0);
for(const n of [393,10000]){
 const index=new HistoryReadIndex(),owner=new HistoryOwner(),inputs=Array.from({length:n},(_,i)=>input(i+1));
 let results=index.update('A',inputs);
 owner.update('A',results.map(r=>r.row));a.equal(owner.computations(),n);
 for(let i=0;i<200;i++){
  const pos=i%n,other=(pos+1)%n,prior=results[other],count=index.computations(),before=index.version();
  inputs[pos]=input(pos+1,now-i-2000);
  results=index.update('A',inputs);
  a.strictEqual(results[other],prior);a.equal(index.computations(),count+1);a.equal(index.version(),before+1);
  owner.update('A',results.map(r=>r.row));
  const full=new HistoryOwner();full.update('A',inputs.map(r=>readHistorySource(r).row));
  a.deepEqual(owner.rows('all','',now,r=>r.media.title,r=>r.title),full.rows('all','',now,r=>r.media.title,r=>r.title));
 }
 const remaining=inputs.slice(1);owner.update('A',index.update('A',remaining).map(r=>r.row));
 a(!owner.rows('all','',now,r=>r.media.title,r=>r.title).some(r=>r.episode?.media.id==='show:1'));
 owner.update('B',index.update('B',[]).map(r=>r.row));a.equal(owner.rows('all','',now,r=>r.media.title,r=>r.title).length,0);
}
console.log('Build120 history index 393/10000 x 200, full equivalence, identity and membership cases passed');
""",encoding="utf-8")
    subprocess.run(["node","test.cjs"],cwd=work,check=True)
page=(root/"pages/Index.ets").read_text()
repo=(root/"data/HistoryRepository.ets").read_text()
assert "this.historyRepository.read(store,account,members,cloud,this.cloudUuid,historyCurrent)" in page
assert "this.historyOwner.update(account,history.rows)" in page
assert "r.queued||hasTrackingEvidence(r)" in page
assert "projectionReadInputs(bound,ids)" in repo and "projectionReadCatalogs(ids,true)" in repo
assert "allowLocalScope(!!cloud,bound,uuid)" in repo and "store.projectionReadable(revision)" in repo
assert "await store.boundAccount()!==bound" in repo and "token!==this.generation" in repo
assert not any(s in repo for s in ["saveCheckpoint","saveCommon","mark(","POST","DELETE","fetchFullEpisodeCatalog"])
print("Build120 read-only production wiring and scope fences passed")
