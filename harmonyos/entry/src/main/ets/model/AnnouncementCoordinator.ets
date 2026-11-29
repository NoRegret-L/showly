import { AnnouncementOwner, AnnouncementInput, AnnouncementOptions, AnnouncementSnapshot, Announcement, emptyAnnouncements } from './AnnouncementOwner';
import { Media, PersonalMovie, validReleaseDate } from './Media';
import { CalendarSource } from './CalendarRules';
import { PersonalLibraryRow, hasTrackingEvidence } from './PersonalLibrary';
export interface AnnouncementSources { members:PersonalLibraryRow[]; shows:CalendarSource[]; movies:PersonalMovie[]; showsReady:boolean; moviesReady:boolean; }
export interface AnnouncementTarget {scope:string; id:string; season:number;}
const PREFIX='showlyharmony://announcement/';
function validScope(scope:string):boolean{return scope==='device'||/^account:[A-Za-z0-9_-]+$/.test(scope);}
export function announcementUri(scope:string,id:string,season:number):string{return PREFIX+encodeURIComponent(scope)+'/'+id+'/'+season;}
export function parseAnnouncementUri(uri:string):AnnouncementTarget|undefined{
 if(!uri.startsWith(PREFIX)){return undefined;}
 const parts=uri.substring(PREFIX.length).split('/');if(parts.length!==3){return undefined;}
 try{const scope=decodeURIComponent(parts[0]),id=parts[1],season=Number(parts[2]);
  if(!validScope(scope)||! /^(show|movie):[1-9][0-9]*$/.test(id)||!Number.isSafeInteger(Number(id.split(':')[1]))||!Number.isSafeInteger(season)||season<0||String(season)!==parts[2]||(id.startsWith('movie:')&&season!==0)){return undefined;}
  return {scope:scope,id:id,season:season};
 }catch(error){return undefined;}
}
export function resolveAnnouncementTarget(target:AnnouncementTarget,scope:string,members:PersonalLibraryRow[]):Media|undefined{
 if(!scope||target.scope!==scope){return undefined;}
 return members.find((row:PersonalLibraryRow)=>row.media.id===target.id&&(row.queued||hasTrackingEvidence(row)))?.media;
}
interface RegistryIdentity {scope:string; id:string; at:number;}
export function registryIdentity(key:string):RegistryIdentity|undefined{
 try{const parts=JSON.parse(key) as (string|number)[];if(!Array.isArray(parts)||parts.length!==4||parts[0]!=='showly'||typeof parts[1]!=='string'||typeof parts[2]!=='string'||typeof parts[3]!=='number'||!Number.isSafeInteger(parts[3])){return undefined;}
 const match=/^(show:[1-9][0-9]*):[1-9][0-9]*:[1-9][0-9]*$/.exec(parts[2]);const id=match?match[1]:/^movie:[1-9][0-9]*$/.test(parts[2])?parts[2]:'';
 if(!id){return undefined;}return {scope:parts[1],id:id,at:parts[3]};
 }catch(error){return undefined;}
}
export function preserveNative(plan:AnnouncementSnapshot,options:AnnouncementOptions,key:string,now:number,unknown?:Set<string>,excluded?:Set<string>,members?:Set<string>):boolean{
 const prior=registryIdentity(key);if(!prior||!plan.scope||prior.scope!==plan.scope||prior.at<=now){return false;}
 if(plan.memberIds&&!(members?members.has(prior.id):plan.memberIds.includes(prior.id))){return false;}
 if(excluded?excluded.has(prior.id):(plan.excludedIds??[]).includes(prior.id)){return false;}
 const show=prior.id.startsWith('show:');if(show&&!options.episodes||!show&&!options.movies){return false;}
 return !!(show?plan.preserveShows:plan.preserveMovies)||(unknown?unknown.has(prior.id):(plan.uncertainIds??[]).includes(prior.id));
}
// Each domain owns its candidate cache. Missing data is not deletion evidence.
export class AnnouncementCoordinator{
 private shows:AnnouncementOwner=new AnnouncementOwner();
 private movies:AnnouncementOwner=new AnnouncementOwner();
 private value:AnnouncementSnapshot=emptyAnnouncements();
 private key:string='';
 snapshot():AnnouncementSnapshot{return this.value;}
 computations():number{return this.shows.computations()+this.movies.computations();}
 clear():AnnouncementSnapshot{this.shows=new AnnouncementOwner();this.movies=new AnnouncementOwner();this.key='';this.value={scope:'',revision:this.value.revision+1,rows:[]};return this.value;}
 update(scope:string,options:AnnouncementOptions,sources:AnnouncementSources,now:number,title:(m:Media)=>string,release:(m:Media)=>string,held:(m:Media)=>boolean,hidden:(m:Media)=>boolean):AnnouncementSnapshot{
  const shows=new Map<string,CalendarSource>(),movies=new Map<string,PersonalMovie>();
  if(sources.showsReady){for(const source of sources.shows){shows.set(source.media.id,source);}}
  if(sources.moviesReady){for(const source of sources.movies){movies.set(source.media.id,source);}}
  const si:AnnouncementInput[]=[],mi:AnnouncementInput[]=[],unknown:string[]=[],excluded:string[]=[],members:string[]=[];
  const preserveShows=options.episodes&&!sources.showsReady,preserveMovies=options.movies&&!sources.moviesReady;
  if(scope){for(const member of sources.members){
   const m=member.media;if(!/^(show|movie):[1-9][0-9]*$/.test(m.id)){continue;}
   const movie=m.kind==='movie',tracked=hasTrackingEvidence(member),hold=held(m),hide=hidden(m);
   if(hide||(movie?!options.movies||!member.queued:!options.episodes||(!tracked&&!member.queued)||tracked&&hold)){excluded.push(m.id);continue;}
   members.push(m.id);
   if(movie?preserveMovies:preserveShows){continue;}
   const source=shows.get(m.id),meta=movies.get(m.id);
   const date=movie?(meta&&!meta.dateUncertain?meta.released:''):release(m);
   if(movie?!validReleaseDate(date):tracked?(!source?.full||source.watchedIds===undefined):!Number.isFinite(Date.parse(date))){unknown.push(m.id);continue;}
   const row:AnnouncementInput={media:m,title:title(m),tracked:tracked,queued:member.queued,held:hold,hidden:hide,release:date,full:source?.full,watchedIds:source?.watchedIds};
   if(movie){mi.push(row);}else{si.push(row);}
  }}
  const showOptions:AnnouncementOptions={episodes:options.episodes,movies:false,delay:options.delay};
  const movieOptions:AnnouncementOptions={episodes:false,movies:options.movies,delay:0};
  const a=this.shows.update(scope,showOptions,si,now),b=this.movies.update(scope,movieOptions,mi,now);
  unknown.sort();excluded.sort();members.sort();const key=JSON.stringify([scope,a.revision,b.revision,preserveShows,preserveMovies,unknown,excluded,members]);
  if(key===this.key){return this.value;}this.key=key;
  const rows=a.rows.concat(b.rows).sort((x:Announcement,y:Announcement)=>x.at-y.at||x.key.localeCompare(y.key));
  this.value={scope:scope,revision:this.value.revision+1,rows:rows,preserveShows:preserveShows,preserveMovies:preserveMovies,uncertainIds:unknown,excludedIds:excluded,memberIds:members};
  return this.value;
 }
}
