#!/usr/bin/env python3
"""Build116 announcement policy, incremental owner, and native entry contracts."""
from pathlib import Path
import os, shutil, subprocess, tempfile
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for path in (root/"model").glob("*.ets"):
        shutil.copyfile(path,work/(path.stem+".ts"))
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","AnnouncementOwner.ts"],cwd=work,check=True)
    (work/"test.cjs").write_text("""
const assert=require('node:assert/strict');
const {AnnouncementOwner,ANNOUNCEMENT_DELAYS,defaultAnnouncements,validAnnouncements}=require('./AnnouncementOwner');
const now=Date.parse('2026-11-01T09:00:00Z'),hour=3600000;
const iso=n=>new Date(n).toISOString();
const show=(id,air=now+hour*24)=>{const media={id:'show:'+id,title:'Title '+id,kind:'show',year:2026,watched:false};return {media,title:'中文 '+id,tracked:true,queued:false,held:false,hidden:false,release:'',watchedIds:[],full:{media,status:'returning series',fetchedAt:now,seasons:[{number:1,firstAired:'',episodes:[{id:id*10,season:0,number:1,title:'Special',firstAired:iso(air)},{id:id*10+1,season:1,number:1,title:'Pilot',firstAired:iso(air)},{id:id*10+2,season:1,number:2,title:'Second',firstAired:iso(air+hour)}]}]}}};
const options={episodes:true,movies:true,delay:0};
assert.deepEqual(ANNOUNCEMENT_DELAYS,[-12,-6,-3,-1,0,1,3,6,12,24]);
assert(!validAnnouncements({...options,delay:2}));
assert.deepEqual(defaultAnnouncements(),{episodes:false,movies:false,delay:0});
for(const delay of ANNOUNCEMENT_DELAYS){
 const owner=new AnnouncementOwner(),r=owner.update('A',{...options,delay},[show(1)],now).rows[0];
 assert.equal(r.at,now+hour*24+delay*hour+60000);assert.equal(r.season,1);assert.equal(r.number,1);
}
const s=show(1);
const o=new AnnouncementOwner();
assert.equal(o.update('A',options,[{...s,watchedIds:[11]}],now).rows[0].number,2);
assert.equal(o.update('A',options,[{...s,watchedIds:undefined}],now).rows.length,0);
assert.equal(o.update('A',options,[{...s,held:true}],now).rows.length,0);
assert.equal(o.update('A',options,[{...s,hidden:true}],now).rows.length,0);
assert.equal(o.update('A',options,[{...s,tracked:false,queued:true,release:iso(now+hour)}],now).rows[0].number,1);
const movie=(date,queued=true)=>({media:{id:'movie:1',title:'Movie',kind:'movie',year:2026,watched:false},title:'电影',tracked:false,queued,held:false,hidden:false,release:date});
assert.equal(o.update('A',options,[movie('2026-11-02')],now).rows[0].at,Date.parse('2026-11-02T12:00:00Z'));
for(const input of [movie('2026-11-31'),movie('2026-12-01'),movie('2026-10-31'),movie('2026-11-02',false)])assert.equal(o.update('A',options,[input],now).rows.length,0);
assert.equal(o.update('A',options,[movie('2026-11-02')],now+hour*3).rows.length,1);
assert.equal(o.update('A',options,[movie('2026-11-01')],now+hour*3).rows.length,0);
assert.equal(o.update('A',options,[show(2,Date.parse('2027-03-01T09:00:00Z'))],now).rows.length,0);
for(const n of [393,10000]){
 const owner=new AnnouncementOwner(),rows=Array.from({length:n},(_,i)=>show(i+1));
 const initial=owner.update('A',options,rows,now);
 assert.equal(initial.rows.length,n);assert.equal(owner.computations(),n);
 for(let cycle=0;cycle<200;cycle++){
  const prior=owner.computations();
  const before=owner.snapshot();
  assert.strictEqual(owner.update('A',options,rows,now+cycle),before);
  assert.equal(owner.computations(),prior);
  const changed=rows.slice(),idx=cycle%n;changed[idx]={...rows[idx],held:true};
  const next=owner.update('A',options,changed,now+cycle);
  assert.equal(next.rows.length,n-1);assert.equal(owner.computations(),prior+1);
  assert(!next.rows.some(r=>r.media.id===rows[idx].media.id));
  assert.equal(owner.update('A',options,rows,now+cycle).rows.length,n);
  assert.equal(owner.computations(),prior+2);
 }
 assert.equal(owner.update('',defaultAnnouncements(),[],now).rows.length,0);
 const fresh=owner.update('B',options,[show(n+1)],now);assert.equal(fresh.scope,'B');assert.equal(fresh.rows.length,1);
 assert.equal(initial.rows.length,n);
}
console.log('Build116: delay/season/movie rules; 393/10000 x 200 stable and single-title changes; scope isolation passed');
""",encoding="utf-8")
    subprocess.run(["node","test.cjs"],cwd=work,env={**os.environ,"TZ":"UTC"},check=True)
page=(root/"pages/Index.ets").read_text()
native=(root/"data/AnnouncementService.ets").read_text()
settings=(root/"data/ClientSettings.ets").read_text()
assert "this.suspendAnnouncements();" in page and "private announcementScope()" in page
assert "this.progressFlagScope===scope&&this.collectionScope===scope" in page
assert "this.refreshAnnouncements();" in page and "AnnouncementSettings({service:this.announcementService" in page
assert "getAllValidReminders()" in native and "cancelReminder(info.reminderId)" in native and "token!==this.revision" in native
assert "publishReminder(req)" in native and "requestEnableNotification(context)" in native
assert "'announcements:'+scope" in settings
assert "ohos.permission.PUBLISH_AGENT_REMINDER" in (root.parent/"module.json5").read_text()
assert "TraktAuth" not in native and "EpisodeStore" not in native
print("Build116: native request, scope fences, local preferences, and no sync write path (source contracts)")
