#!/usr/bin/env python3
"""Build118: evidence-aware notification reconciliation and safe target routing."""
from pathlib import Path
import os, shutil, subprocess, tempfile
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for path in (root/"model").glob("*.ets"):
        shutil.copyfile(path,work/(path.stem+".ts"))
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","AnnouncementCoordinator.ts"],cwd=work,check=True)
    (work/"test.cjs").write_text("""
const a=require('node:assert/strict');
const {AnnouncementCoordinator,announcementUri,parseAnnouncementUri,resolveAnnouncementTarget,preserveNative,registryIdentity}=require('./AnnouncementCoordinator');
const {AnnouncementOwner,validAnnouncements}=require('./AnnouncementOwner');
const now=Date.parse('2026-11-01T15:00:00Z'),hour=3600000,scope='account:A',opts={episodes:true,movies:true,delay:0};
const media=(kind,id)=>({id:kind+':'+id,title:kind+id,kind,year:2026,watched:false});
const member=(m,queued=true,tracked=false)=>({media:m,queued,watched:false,localEpisodes:tracked?1:-1,cloudEpisodes:-1});
const show=(id)=>{const m=media('show',id);return {media:m,queued:false,watchedIds:[],full:{media:m,status:'returning series',fetchedAt:now,seasons:[{number:1,firstAired:'',episodes:[{id:id,season:1,number:1,title:'Pilot',firstAired:new Date(now+hour*24).toISOString()}]}]}}};
const movie={media:media('movie',1),released:'2026-11-02',cloudWatched:false,cloudWatchlist:true,localOnly:false};
const title=m=>m.title,release=m=>'',no=m=>false;
const group=(s,r)=>JSON.stringify(['showly',s,r.key,r.at]);
const c=new AnnouncementCoordinator();
const s=show(1),members=[member(s.media,false,true),member(movie.media)];
const src={members,shows:[s],movies:[movie],showsReady:true,moviesReady:true};
const apply=(data=src,options=opts,at=now,account=scope)=>c.update(account,options,data,at,title,release,no,no);
const initial=apply();a.equal(initial.rows.length,2);a.strictEqual(apply(),initial);
const future=initial.rows.find(r=>r.media.kind==='movie');a.equal(future.at,Date.parse('2026-11-02T12:00:00Z'));
const sr=initial.rows.find(r=>r.media.kind==='show'),sk=group(scope,sr),mk=group(scope,future);
a.equal(registryIdentity(sk).id,'show:1');a.equal(registryIdentity('unrelated'),undefined);
const partial=apply({...src,showsReady:false});a(partial.preserveShows);a.equal(partial.rows.length,1);
a(preserveNative(partial,opts,sk,now));
const held=c.update(scope,opts,{...src,showsReady:false},now,title,release,m=>m.id==='show:1',no);a(!preserveNative(held,opts,sk,now));a(!preserveNative(partial,opts,mk,now));a(!preserveNative(partial,opts,group('account:B',sr),now));
const unknown=apply({...src,shows:[]});a(unknown.uncertainIds.includes(s.media.id));a(preserveNative(unknown,opts,sk,now));
const missingMovie=apply({...src,movies:[]});a(preserveNative(missingMovie,opts,mk,now));a(!preserveNative(missingMovie,{...opts,movies:false},mk,now));
const disabled=apply({...src,showsReady:false},{...opts,episodes:false});a(!preserveNative(disabled,{...opts,episodes:false},sk,now));
const removed=apply({...src,members:[member(movie.media)]});a(!preserveNative(removed,opts,sk,now));
const removedPartial=apply({...src,members:[member(movie.media)],showsReady:false});a(removedPartial.preserveShows);a(!preserveNative(removedPartial,opts,sk,now));
const removedMovie=apply({...src,members:[member(s.media,false,true)],moviesReady:false});a(removedMovie.preserveMovies);a(!preserveNative(removedMovie,opts,mk,now));
a(!preserveNative(apply(src,opts,now,'account:B'),opts,sk,now));
const uri=announcementUri(scope,'show:1',1),target=parseAnnouncementUri(uri);
a.deepEqual(target,{scope,id:'show:1',season:1});a.equal(resolveAnnouncementTarget(target,scope,members).id,'show:1');a.equal(resolveAnnouncementTarget(target,'account:B',members),undefined);a.equal(resolveAnnouncementTarget(target,scope,[]),undefined);
for(const invalid of ['showlyharmony://trakt','showlyharmony://announcement/account%3AA/show:0/1','showlyharmony://announcement/account%3AA/movie:1/1','showlyharmony://announcement/account%3AA/show:1/-1','showlyharmony://announcement/account%3AA/show:1/01','showlyharmony://announcement/%zz/show:1/1','showlyharmony://announcement/account%3AA/show:1/1?x=1'])a.equal(parseAnnouncementUri(invalid),undefined);
a(validAnnouncements({...opts,rich:true}));a(!validAnnouncements({...opts,rich:'true'}));
const o=new AnnouncementOwner(),input={media:movie.media,title:'Movie',tracked:false,queued:true,held:false,hidden:false,release:movie.released};
a.equal(o.update(scope,opts,[input],now).rows[0].at,Date.parse('2026-11-02T12:00:00Z'));
a.equal(o.update(scope,opts,[{...input,release:'2026-11-01'}],now).rows.length,0);
for(const n of [393,10000]){
 const co=new AnnouncementCoordinator(),shows=Array.from({length:n},(_,i)=>show(i+1)),rows=shows.map(s=>member(s.media,false,true));
 rows.push(member(movie.media));const all={members:rows,shows,movies:[movie],showsReady:true,moviesReady:true};
 const run=(source=all,at=now)=>co.update(scope,opts,source,at,title,release,no,no);
 run();a.equal(co.computations(),n+1);
 for(let i=0;i<200;i++){
  const before=co.snapshot(),count=co.computations();
  a.strictEqual(run(all,now+i),before);a.equal(co.computations(),count);
  const changed=shows.slice();const ix=i%n;changed[ix]={...shows[ix],watchedIds:[ix+1]};
  const next=run({...all,shows:changed},now+i);a.equal(next.rows.length,n);a.equal(co.computations(),count+1);
  a.equal(run(all,now+i).rows.length,n+1);a.equal(co.computations(),count+2);
 }
 a.equal(co.clear().rows.length,0);
}
console.log('Build118: 393/10000 x 200; domain cache, ID invalidation, unknown preservation, account and URI guards, movie noon passed');
""",encoding="utf-8")
    subprocess.run(["node","test.cjs"],cwd=work,env={**os.environ,"TZ":"UTC"},check=True)
service=(root/"data/AnnouncementService.ets").read_text()
page=(root/"pages/Index.ets").read_text()
ability=(root/"entryability/EntryAbility.ets").read_text()
assert "preserveNative(plan,opts,key,now,uncertain,excluded,members)" in service and "registryIdentity(key)" in service
assert "info.reminderReq.wantAgent?.uri===uri" in service and "uri:announcementUri(" in service
assert "this.announcementService.armForegroundWake" in page and "this.announcementService.stopForegroundWake()" in page
assert "resolveAnnouncementTarget(target,scope,this.personalLibrary())" in page and "this.announcementRoute='';" in page
assert "parseAnnouncementUri(want.uri)" in ability and "traktAuth.receive(want.uri)" in ability
assert "TraktAuth" not in service and "EpisodeStore" not in service
print("Build118: native registry identity, foreground wake and route source contracts passed")
