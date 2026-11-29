import { common } from '@kit.AbilityKit';
import { reminderAgentManager } from '@kit.BackgroundTasksKit';
import { notificationManager } from '@kit.NotificationKit';
import { Announcement, AnnouncementSnapshot, AnnouncementOptions, emptyAnnouncements, defaultAnnouncements } from '../model/AnnouncementOwner';
import { announcementUri, preserveNative, registryIdentity } from '../model/AnnouncementCoordinator';
export interface AnnouncementUi { plan:AnnouncementSnapshot; options:AnnouncementOptions; status:string; busy:boolean; scheduled:number; }
export function initialAnnouncementUi():AnnouncementUi{return {plan:emptyAnnouncements(),options:defaultAnnouncements(),status:'未开启',busy:false,scheduled:0};}
function group(scope:string,row:Announcement):string{return JSON.stringify(['showly',scope,row.key,row.at]);}
// Single serialized system reconciliation. The OS is the durable registry;
// no Trakt token, queue, history, or write authority enters this service.
export class AnnouncementService{
 private ui:AnnouncementUi=initialAnnouncementUi();
 private listeners:((ui:AnnouncementUi)=>void)[]=[];
 private revision:number=0;
 private running:boolean=false;
 private pending:boolean=false;
 private deferred:boolean=false;
 private clearing:boolean=false;
 private wake:number=-1;
 private wakeAt:number=0;
 stopForegroundWake():void{if(this.wake>=0){clearTimeout(this.wake);}this.wake=-1;this.wakeAt=0;}
 armForegroundWake(visible:boolean,refresh:()=>void):void{
  if(!visible||this.deferred||!this.ui.plan.scope||(!this.ui.options.episodes&&!this.ui.options.movies)){this.stopForegroundWake();return;}
  const now=Date.now(),d=new Date(now);let next=new Date(d.getFullYear(),d.getMonth(),d.getDate()+1).getTime();
  for(const row of this.ui.plan.rows){if(row.at>now){next=Math.min(next,row.at);}}
  if(this.wake>=0&&this.wakeAt===next){return;}this.stopForegroundWake();this.wakeAt=next;
  this.wake=setTimeout(()=>{this.wake=-1;this.wakeAt=0;refresh();},Math.max(0,next-now));
 }
 // Drop UI/private snapshot immediately; leave the native registry untouched
 // until identity and source completeness are positively established.
 defer():void{
  this.stopForegroundWake();if(this.clearing||this.deferred){return;}this.deferred=true;this.revision++;this.pending=false;
  this.ui=initialAnnouncementUi();this.publish('账户或资料暂未核实，保留已安排系统提醒。',false,0);
 }
 cancel(plan:AnnouncementSnapshot,options:AnnouncementOptions):void{this.stopForegroundWake();this.clearing=true;this.apply(plan,options);this.retry();}
 snapshot():AnnouncementUi{return this.ui;}
 subscribe(listener:(ui:AnnouncementUi)=>void):void{this.listeners.push(listener);listener(this.ui);}
 unsubscribe(listener:(ui:AnnouncementUi)=>void):void{this.listeners=this.listeners.filter((l:(ui:AnnouncementUi)=>void)=>l!==listener);}
 private publish(status:string,busy:boolean,scheduled:number):void{this.ui={plan:this.ui.plan,options:this.ui.options,status:status,busy:busy,scheduled:scheduled};for(const l of this.listeners){l(this.ui);}}
 apply(plan:AnnouncementSnapshot,options:AnnouncementOptions):void{
  if(plan.scope){this.clearing=false;}
  const same=!this.deferred&&this.ui.plan===plan&&JSON.stringify(this.ui.options)===JSON.stringify(options);
  if(same){return;}this.deferred=false;this.ui={plan:plan,options:options,status:'等待核对系统提醒',busy:true,scheduled:0};this.revision++;this.pending=true;this.publish(this.ui.status,true,0);this.drain();
 }
 retry():void{if(this.deferred){return;}this.revision++;this.pending=true;this.drain();}
 async authorize(context:common.UIAbilityContext):Promise<boolean>{
  try{if(!await notificationManager.isNotificationEnabled()){await notificationManager.requestEnableNotification(context);}return await notificationManager.isNotificationEnabled();}catch(error){return false;}
 }
 private async drain():Promise<void>{
  if(this.running){return;}this.running=true;
  try{while(this.pending){this.pending=false;const token=this.revision,plan=this.ui.plan,opts=this.ui.options;let count=0;
   try{
    const native=await reminderAgentManager.getAllValidReminders();
    if(token!==this.revision){continue;}
    const desired=new Map<string,Announcement>();
    if(plan.scope&&(opts.episodes||opts.movies)){for(const row of plan.rows){if(row.at>Date.now()){desired.set(group(plan.scope,row),row);}}}
    const retained=new Set<string>(),used=new Set<number>();
    // All reminders belong to this dedicated app subsystem. Unknown or
    // stale records are removed rather than adopted into another account.
    const now=Date.now(),uncertain=new Set<string>(plan.uncertainIds??[]),excluded=new Set<string>(plan.excludedIds??[]),members=new Set<string>(plan.memberIds??[]);
    for(const info of native){
     if(token!==this.revision){break;}
     const key=info.reminderReq.groupId??'';
     const identity=registryIdentity(key);
     if(!identity){used.add(info.reminderReq.notificationId??0);continue;}
     // Never race a due notification's delivery by canceling it merely
     // because the next candidate has become eligible. Explicit disable or
     // account removal still cancels this subsystem's native records.
     if(identity.scope===plan.scope&&identity.at<=now&&(identity.id.startsWith('show:')?opts.episodes:opts.movies)&&!excluded.has(identity.id)&&(!plan.memberIds||members.has(identity.id))&&(!!opts.rich||info.reminderReq.title==='Showly 影视提醒')){used.add(info.reminderReq.notificationId??0);continue;}
     const row=desired.get(key),uri=row?announcementUri(plan.scope,row.media.id,row.season):'';
     const expectedTitle=row&&opts.rich?row.title:'Showly 影视提醒';
     const expectedContent=row&&opts.rich?row.content:'有影视播出或上映，请打开应用查看提醒计划。';
     const exact=!!row&&info.reminderReq.title===expectedTitle&&info.reminderReq.content===expectedContent&&info.reminderReq.wantAgent?.uri===uri;
     const preserve=!row&&preserveNative(plan,opts,key,now,uncertain,excluded,members)&&(!!opts.rich||info.reminderReq.title==='Showly 影视提醒');
     if(retained.has(key)||(!exact&&!preserve)){await reminderAgentManager.cancelReminder(info.reminderId);}
     else{retained.add(key);used.add(info.reminderReq.notificationId??0);count++;}
    }
    if(token!==this.revision){continue;}
    if(!desired.size){this.publish(count?'资料暂不完整，保留 '+count+' 条已有提醒':'无待安排提醒',false,count);continue;}
    if(!await notificationManager.isNotificationEnabled()){if(token===this.revision){this.publish('系统通知未授权',false,count);}continue;}
    let nextId=1;
    for(const row of plan.rows){
     if(token!==this.revision){break;}
     const key=group(plan.scope,row);if(!desired.has(key)||retained.has(key)||row.at<=Date.now()){continue;}
     while(used.has(nextId)){nextId++;}const id=nextId++;used.add(id);
     const d=new Date(row.at);
     const req:reminderAgentManager.ReminderRequestCalendar={
      reminderType:reminderAgentManager.ReminderType.REMINDER_TYPE_CALENDAR,
      dateTime:{year:d.getFullYear(),month:d.getMonth()+1,day:d.getDate(),hour:d.getHours(),minute:d.getMinutes(),second:d.getSeconds()},
      // Generic content is the privacy default; rich titles require an
      // explicit account-scoped lock-screen disclosure opt-in.
      title:opts.rich?row.title:'Showly 影视提醒',content:opts.rich?row.content:'有影视播出或上映，请打开应用查看提醒计划。',
      notificationId:id,groupId:key,ringDuration:0,
      slotType:notificationManager.SlotType.CONTENT_INFORMATION,
      wantAgent:{pkgName:'com.noregret.showly.harmony',abilityName:'EntryAbility',uri:announcementUri(plan.scope,row.media.id,row.season)}
     };
     const reminderId=await reminderAgentManager.publishReminder(req);
     if(token!==this.revision){await reminderAgentManager.cancelReminder(reminderId);break;}
     retained.add(key);count++;
    }
    if(token===this.revision){this.publish('系统已接受或保留 '+count+' 条提醒',false,count);}
   }catch(error){if(token===this.revision){this.publish('系统提醒未全部安排：可能受设备权限、管控或数量限制。可查看本地计划。',false,count);}}
  }}finally{this.running=false;if(this.pending){this.drain();}else{this.clearing=false;}}
 }
}
