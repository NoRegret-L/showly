import { AnnouncementOptions, ANNOUNCEMENT_DELAYS } from '../model/AnnouncementOwner';
import { AnnouncementService, AnnouncementUi, initialAnnouncementUi } from '../data/AnnouncementService';
import { Media } from '../model/Media';
import { ArtworkImage } from './ArtworkImage';
@Component
export struct AnnouncementSettings{
 service:AnnouncementService=new AnnouncementService();
 @State ui:AnnouncementUi=initialAnnouncementUi();
 onChange:(options:AnnouncementOptions)=>void=()=>{};
 onRetry:()=>void=()=>{};
 onOpen:(media:Media,season:number)=>void=()=>{};
 artwork:(media:Media)=>string=()=>'';
 private listener:(ui:AnnouncementUi)=>void=(ui:AnnouncementUi)=>{this.ui=ui;};
 aboutToAppear():void{this.service.subscribe(this.listener);}
 aboutToDisappear():void{this.service.unsubscribe(this.listener);}
 build(){
  Column({space:10}){
   Text('播出提醒').fontSize(18).fontWeight(FontWeight.Medium).width('100%')
   Row(){Text('剧集与新季度提醒').layoutWeight(1);Toggle({type:ToggleType.Switch,isOn:this.ui.options.episodes}).enabled(!!this.ui.plan.scope&&!this.ui.busy).onChange((v:boolean)=>{this.onChange({episodes:v,movies:this.ui.options.movies,delay:this.ui.options.delay,rich:this.ui.options.rich});})}.width('100%')
   Row(){Text('电影上映提醒').layoutWeight(1);Toggle({type:ToggleType.Switch,isOn:this.ui.options.movies}).enabled(!!this.ui.plan.scope&&!this.ui.busy).onChange((v:boolean)=>{this.onChange({episodes:this.ui.options.episodes,movies:v,delay:this.ui.options.delay,rich:this.ui.options.rich});})}.width('100%')
   Row(){Text('通知显示影视名称（可能在锁屏显示）').layoutWeight(1);Toggle({type:ToggleType.Switch,isOn:!!this.ui.options.rich}).enabled(!!this.ui.plan.scope&&!this.ui.busy).onChange((v:boolean)=>{this.onChange({episodes:this.ui.options.episodes,movies:this.ui.options.movies,delay:this.ui.options.delay,rich:v});})}.width('100%')
   Text('剧集提醒时间').fontSize(14).width('100%')
   Flex({wrap:FlexWrap.Wrap}){
    ForEach(ANNOUNCEMENT_DELAYS,(delay:number)=>{
     Button((delay===0?'播出时':delay<0?'提前 '+(-delay)+' 小时':'延后 '+delay+' 小时')+(this.ui.options.delay===delay?' ✓':'')).fontSize(12).margin(3).enabled(!!this.ui.plan.scope&&!this.ui.busy).onClick(()=>{this.onChange({episodes:this.ui.options.episodes,movies:this.ui.options.movies,delay:delay,rich:this.ui.options.rich});})
    },(delay:number)=>delay.toString())
   }.width('100%')
   Text(this.ui.status).fontSize(13).width('100%')
   Text('本地计划 '+this.ui.plan.rows.length+' 条 · 系统接受 '+this.ui.scheduled+' 条').fontSize(13).width('100%')
   if(this.ui.plan.rows.length>0){
    Row({space:8}){ArtworkImage({uri:this.artwork(this.ui.plan.rows[0].media),widthValue:48,ratio:2/3,onFailure:()=>{}});Text('最近提醒：'+this.ui.plan.rows[0].title).fontSize(15).layoutWeight(1)}.width('100%')
    Text(new Date(this.ui.plan.rows[0].at).toLocaleString()+' · '+this.ui.plan.rows[0].content).fontSize(12).width('100%')
    Button('查看对应影视详情').onClick(()=>{const row=this.ui.plan.rows[0];if(row){this.onOpen(row.media,row.season);}})
   }
   if(this.ui.plan.preserveShows||this.ui.plan.preserveMovies||(this.ui.plan.uncertainIds??[]).length>0){Text('部分资料未齐，保留已有提醒，待核实后更新。').fontSize(12).width('100%')}
   Button('核对系统授权与提醒').enabled(!this.ui.busy).onClick(()=>{this.onRetry();})
   Text('系统定时提醒能力受设备管控。未安排成功的计划不会显示为已送达。暂缓观看的追剧不安排提醒；电影按原版上映日中午规则。').fontSize(12).width('100%')
  }.width('100%')
 }
}
