import { Media, validReleaseDate } from './Media';
import { FullEpisodeCatalog, ScheduledEpisode } from './ShowCatalog';
export const ANNOUNCEMENT_DELAYS:number[]=[-12,-6,-3,-1,0,1,3,6,12,24];
const HOUR=3600000, DAY=86400000, DELIVERY_OFFSET=60000;
// Preserve native reminders during uncertain identity/observation; explicit
// logout or a confirmed different account remains a cancellation boundary.
export function announcementDisposition(ready:boolean,scope:string,explicitCancel:boolean):string{return explicitCancel?'cancel':ready&&!!scope?'reconcile':'defer';}
// Same Android policy: three calendar months, movie release within 30 days,
// local noon, and original one-minute show delivery offset.
export interface AnnouncementOptions { episodes:boolean; movies:boolean; delay:number; rich?:boolean; }
export function defaultAnnouncements():AnnouncementOptions{return {episodes:false,movies:false,delay:0};}
export function validAnnouncements(o:AnnouncementOptions):boolean{return !!o&&typeof o.episodes==='boolean'&&typeof o.movies==='boolean'&&ANNOUNCEMENT_DELAYS.includes(o.delay)&&(o.rich===undefined||typeof o.rich==='boolean');}
export interface AnnouncementInput { media:Media; title:string; tracked:boolean; queued:boolean; held:boolean; hidden:boolean; release:string; full?:FullEpisodeCatalog; watchedIds?:number[]; }
export interface Announcement { key:string; media:Media; title:string; content:string; season:number; number:number; at:number; }
export interface AnnouncementSnapshot { scope:string; revision:number; rows:Announcement[]; preserveShows?:boolean; preserveMovies?:boolean; uncertainIds?:string[]; excludedIds?:string[]; memberIds?:string[]; }
export function emptyAnnouncements():AnnouncementSnapshot{return {scope:'',revision:0,rows:[]};}
function horizon(now:number):number{
 const d=new Date(now),day=d.getUTCDate();d.setUTCDate(1);d.setUTCMonth(d.getUTCMonth()+3);
 const end=new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,0)).getUTCDate();d.setUTCDate(Math.min(day,end));return d.getTime();
}
function showRow(i:AnnouncementInput,season:number,number:number,at:number,delay:number):Announcement{
 return {key:i.media.id+':'+season+':'+number,media:i.media,title:i.title+' · S'+season+'E'+number,content:number===1?(delay<0?'新季度即将播出':'新季度已播出'):(delay<0?'新剧集即将播出':'新剧集已播出'),season:season,number:number,at:at};
}
interface Candidate { row?:Announcement; until:number; nextAir:number; }
function candidate(i:AnnouncementInput,o:AnnouncementOptions,now:number,limit:number):Candidate{
 const none:Candidate={until:Number.MAX_SAFE_INTEGER,nextAir:Number.MAX_SAFE_INTEGER};
 if(i.hidden){return none;}
 if(i.media.kind==='movie'){
  if(!o.movies||!i.queued){return none;}
  const release=validReleaseDate(i.release);if(!release){return none;}
  const d=new Date(now), utc=Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),d.getUTCDate()), day=Date.parse(release+'T00:00:00Z');
  const noon=new Date(d.getFullYear(),d.getMonth(),d.getDate(),12,0,0,0).getTime();
  const tomorrow=new Date(d.getFullYear(),d.getMonth(),d.getDate()+1).getTime();
  none.until=Math.min(tomorrow, noon>now?noon:tomorrow,utc+DAY);
  const days=(day-utc)/DAY;
  if(days<0||days>=30){return none;}
  const releaseDay=new Date(day);const at=new Date(releaseDay.getUTCFullYear(),releaseDay.getUTCMonth(),releaseDay.getUTCDate(),12,0,0,0).getTime();if(at<=now){return none;}
  none.row={key:i.media.id,media:i.media,title:i.title,content:'电影上映提醒',season:0,number:0,at:at};return none;
 }
 if(i.media.kind!=='show'||!o.episodes){return none;}
 const delay=o.delay*HOUR, from=delay<0?now:now-delay-DELIVERY_OFFSET;
 if(i.tracked&&!i.held&&i.watchedIds!==undefined){
  const watched=new Set<number>(i.watchedIds);let best:ScheduledEpisode|undefined;
  for(const season of i.full?.seasons??[]){for(const ep of season.episodes){
   if(ep.season<=0||ep.number<=0||watched.has(ep.id)){continue;}
   const air=Date.parse(ep.firstAired);if(!Number.isFinite(air)||air<=from){continue;}
   if(air>limit){none.nextAir=Math.min(none.nextAir,air);continue;}
   if(!best||ep.season<best.season||(ep.season===best.season&&ep.number<best.number)){best=ep;}
  }}
  if(best){const air=Date.parse(best.firstAired);const trigger=air+delay+DELIVERY_OFFSET;none.until=trigger;
   if(trigger>now){none.row=showRow(i,best.season,best.number,trigger,o.delay);}
  }
 }else if(i.queued&&!i.tracked){
  const air=Date.parse(i.release);if(Number.isFinite(air)&&air>from&&air+delay+DELIVERY_OFFSET>now){none.row=showRow(i,1,1,air+delay+DELIVERY_OFFSET,o.delay);none.until=air+delay+DELIVERY_OFFSET;}
 }
 return none;
}
interface CachedAnnouncement { input:AnnouncementInput; options:string; now:number; result:Candidate; }
function sameInput(a:AnnouncementInput,b:AnnouncementInput):boolean{return a.media.id===b.media.id&&a.media.title===b.media.title&&a.media.year===b.media.year&&a.title===b.title&&a.tracked===b.tracked&&a.queued===b.queued&&a.held===b.held&&a.hidden===b.hidden&&a.release===b.release&&a.full===b.full&&a.watchedIds===b.watchedIds;}
export function announcementSignature(row:Announcement):string{return JSON.stringify([row.key,row.at,row.title,row.content]);}
export class AnnouncementOwner{
 private value:AnnouncementSnapshot=emptyAnnouncements();
 private cache:Map<string,CachedAnnouncement>=new Map<string,CachedAnnouncement>();
 private visits:number=0;
 snapshot():AnnouncementSnapshot{return this.value;}
 computations():number{return this.visits;}
 update(scope:string,options:AnnouncementOptions,inputs:AnnouncementInput[],now:number):AnnouncementSnapshot{
  if(scope!==this.value.scope){this.cache.clear();}
  const optionKey=JSON.stringify(options),limit=horizon(now),rows:Announcement[]=[],seen=new Set<string>();
  if(scope&&validAnnouncements(options)){for(const i of inputs){
   if(seen.has(i.media.id)){continue;}seen.add(i.media.id);
   let old=this.cache.get(i.media.id);
   if(!old||old.options!==optionKey||!sameInput(old.input,i)||now<old.now||now>=old.result.until||limit>=old.result.nextAir){
    old={input:i,options:optionKey,now:now,result:candidate(i,options,now,limit)};this.cache.set(i.media.id,old);this.visits++;
   }
   if(old.result.row&&old.result.row.at>now){rows.push(old.result.row);}
  }}
  for(const id of this.cache.keys()){if(!seen.has(id)){this.cache.delete(id);}}
  rows.sort((a:Announcement,b:Announcement)=>a.at-b.at||a.key.localeCompare(b.key));
  if(scope!==this.value.scope||rows.length!==this.value.rows.length||rows.some((r:Announcement,n:number)=>announcementSignature(r)!==announcementSignature(this.value.rows[n]))){this.value={scope:scope,revision:this.value.revision+1,rows:rows};}
  return this.value;
 }
}
