import { QuietAction } from './ShowlyVisual';
import { Media } from '../model/Media';
import { PartArtwork } from './PartArtwork';
import { collectionSpoilerText } from '../model/CollectionViewOwner';
import { LazyRows } from '../model/LazyRows';
import { EpisodeDisplayRow } from '../model/EpisodeRowsOwner';
import { EpisodeDetailOwner, EpisodeSelectionSnapshot, emptyEpisodeSelection, episodeAvailability } from '../model/EpisodeDetailOwner';
// Only the current season is supplied to the native list. Confirmation and
// data-source ownership belong to this child, not to the global screen.
@Component
export struct DetailEpisodeList {
  @Prop @Watch('resetDetailScope') scope:string='';
  @Prop count: number=0;
  @Prop @Watch('refreshSelected') revision:number=0;
  @State selectedRow?:EpisodeDisplayRow=undefined;
  private refreshSelected():void{const i=this.source.indexOfId(this.detail.id.toString());this.selectedRow=this.detail.id>0&&i>=0?this.source.getData(i):undefined;}
  @Prop title: string='';
  @Prop season: number=0;
  @Prop completed: number=0;
  @Prop eligibleCount:number=0;
  @Prop editable: boolean=false;
  @Prop busy: boolean=false;
  @Prop status: string='';
  @Prop item:Media={id:'',kind:'show',title:'',year:0,watched:false};
  @Prop cacheDir:string='';
  @Prop hideRating:boolean=false;
  @Prop hideTitle:boolean=false;
  @Prop tapReveal:boolean=true;
  private detailOwner:EpisodeDetailOwner=new EpisodeDetailOwner();
  @State detail:EpisodeSelectionSnapshot=emptyEpisodeSelection();
  aboutToAppear():void{this.resetDetailScope();}
  private resetDetailScope():void{this.detail=this.detailOwner.activate(this.scope);this.actionEpisode=0;this.revealed=0;this.confirming=false;this.refreshSelected();}
  private toggleDetail(id:number):void{this.detail=this.detailOwner.select(this.scope,this.detail.id===id?0:id);this.refreshSelected();}
  @State actionEpisode:number=0;
  @State revealed:number=0;
  @State confirming: boolean=false;
  @State confirmWatched: boolean=true;
  source: LazyRows<EpisodeDisplayRow>=new LazyRows<EpisodeDisplayRow>();
  onBack: ()=>void=()=>{};
  onToggle: (id: number,watched: boolean)=>void=()=>{};
  onMarkSeason: (watched: boolean)=>void=()=>{};
  onQuickProgress:(id:number)=>void=()=>{};
  onRate:(id:number,label:string)=>void=()=>{};
  onComments:(id:number,episode:number)=>void=()=>{};
  build() {
    Stack({alignContent:Alignment.TopStart}){
    List({ space: 8 }) {
      ListItem() {
        Column({ space: 8 }) {
          Row({space:8}){QuietAction({label:'返回详情',onTap:()=>{this.onBack();}});Text(this.title+(this.season===0?' · 特别篇':' · 第 '+this.season+' 季')).fontSize(18).fontWeight(FontWeight.Medium).maxLines(2).textOverflow({overflow:TextOverflow.Ellipsis}).layoutWeight(1)}.width('100%')
          Text(this.season===0?'特别篇 · '+this.count+' 集 · 独立观看记录':('已看 '+this.completed+' / '+this.eligibleCount+' 已播集 · 目录 '+this.count+' 集')).fontSize(13).fontColor($r('app.color.showly_secondary')).width('100%')
          if(this.eligibleCount>0){Progress({value:this.completed,total:this.eligibleCount,type:ProgressType.Linear}).width('100%').color($r('app.color.showly_accent')).style({strokeWidth:4})}
          if (this.status) { Text(this.status).fontSize(12).width('100%') }
          if(this.season!==0){Row({ space: 8 }) {
            Button('整季已看').layoutWeight(1).enabled(this.editable && !this.busy && this.completed<this.eligibleCount)
              .onClick(()=>{ this.confirmWatched=true; this.confirming=true; })
            Button('整季撤销').layoutWeight(1).enabled(this.editable && !this.busy && this.completed>0)
              .onClick(()=>{ this.confirmWatched=false; this.confirming=true; })
          }.width('100%')} else {Text('特别篇不计入普通剧集进度。观看及撤销仅保存在本机当前账户，未写入 Trakt；评分沿用原有授权。').fontSize(12).fontColor($r('app.color.showly_secondary')).width('100%')}
          if (this.confirming) {
            Text(this.confirmWatched?'确认将本季已播集全部标记已看？':'确认撤销本季已看状态？同步删除需单独确认。').fontSize(13)
            Row({ space: 8 }) {
              Button('取消').layoutWeight(1).onClick(()=>{ this.confirming=false; })
              Button('确认').layoutWeight(1).enabled(this.editable && !this.busy)
                .onClick(()=>{ this.confirming=false; this.onMarkSeason(this.confirmWatched); })
            }.width('100%')
          }
        }.width('100%')
      }
      LazyForEach(this.source,(row: EpisodeDisplayRow)=>{
        ListItem() {
          Row({ space: 8 }) {
            if(!this.hideTitle||row.watched||this.revealed===row.id){PartArtwork({item:this.item,urls:row.images??[],cacheDir:this.cacheDir,widthValue:80,ratio:16/9})}
            Column({ space: 3 }) {
              Text('第 '+row.number+' 集').fontSize(14).width('100%')
              if (row.title) { Text(collectionSpoilerText(row.title,this.hideTitle&&!row.watched,this.revealed===row.id)).fontSize(12).maxLines(2).width('100%').fontColor($r('app.color.showly_secondary')) }
              Text(row.firstAired?row.firstAired.substring(0,10):'播出日期待确认').fontSize(11).width('100%')
              if(row.runtime!==undefined){Text(row.runtime+' 分钟').fontSize(11)}
              if(row.rating!==undefined){Text('★ '+collectionSpoilerText(row.rating.toFixed(1),this.hideRating,this.revealed===row.id,true)).fontSize(12)}
              if(row.myRating!==undefined){Text('我的评分 '+row.myRating).fontSize(12)}
              if(this.season===0){Text(row.localSpecial?(row.watched?'本机观看记录 · 未同步':'本机已撤销 · 云端未修改'):row.watched?'云端已看 · 本机操作不修改云端':'观看状态未确认').fontSize(11).width('100%')}
              if(row.eligible===false){Text(episodeAvailability(row.firstAired??'',false,Date.now())).fontSize(11).width('100%')}
              if(row.watched){Text(row.watchedAt&&row.watchedAt>0?'最近观看 '+new Date(row.watchedAt).toLocaleString():'最近观看时间未知').fontSize(11).fontColor($r('app.color.showly_secondary')).width('100%')}
              if(row.plays!==undefined){Text('观看 '+row.plays+' 次').fontSize(11).width('100%')}
              QuietAction({label:this.actionEpisode===row.id?'收起操作':'更多操作',onTap:()=>{this.actionEpisode=this.actionEpisode===row.id?0:row.id;}})
              if(this.actionEpisode===row.id){
                Flex({wrap:FlexWrap.Wrap}){
                  QuietAction({label:'评论',onTap:()=>{this.onComments(row.id,row.number);}})
                  QuietAction({label:'评分',onTap:()=>{this.onRate(row.id,'第 '+this.season+' 季 · 第 '+row.number+' 集');}})
                  QuietAction({label:this.detail.id===row.id?'收起详情':'分集详情',onTap:()=>{this.toggleDetail(row.id);}})
                  if(this.tapReveal&&(this.hideRating||this.hideTitle)){QuietAction({label:'点击揭示',onTap:()=>{this.revealed=this.revealed===row.id?0:row.id;}})}
                  if(this.season!==0&&row.eligible!==false){QuietAction({label:'补齐至本集',available:this.editable&&!this.busy,onTap:()=>{this.onQuickProgress(row.id);}})}
                }.width('100%')

              }
            }.layoutWeight(1)
            Button(row.watched?'✓ 撤销':'○ 已看').fontSize(12).height(40).backgroundColor(Color.Transparent).fontColor($r('app.color.showly_accent')).border({width:1,color:$r('app.color.showly_accent')}).enabled(this.editable && !this.busy && row.eligible!==false)
              .onClick(()=>{ this.onToggle(row.id,!row.watched); })
          }.width('100%').padding(8)
        }
      },(row: EpisodeDisplayRow)=>this.source.keyFor(row.id.toString()))
    }.width('100%').height('100%').padding(16)
    if(this.selectedRow){this.detailContent(this.selectedRow)}
    }.width('100%').height('100%')
  }
  @Builder detailContent(row:EpisodeDisplayRow){
    Scroll(){Column({space:12}){
      Row(){QuietAction({label:'返回分集列表',onTap:()=>{this.toggleDetail(row.id);}});Text(this.title+' · '+(this.season===0?'特别篇':'S'+this.season)+'E'+row.number).fontSize(16).layoutWeight(1)}.width('100%')
      if(!this.hideTitle||row.watched||this.revealed===row.id){PartArtwork({item:this.item,urls:row.images??[],cacheDir:this.cacheDir,widthValue:240,ratio:16/9})}
      Text(collectionSpoilerText(row.title,this.hideTitle&&!row.watched,this.revealed===row.id)).fontSize(21).fontWeight(FontWeight.Medium).width('100%')
      Text(row.firstAired?row.firstAired.substring(0,10):'播出日期待确认').fontSize(13).width('100%')
      if(row.runtime!==undefined){Text(row.runtime+' 分钟').fontSize(13).width('100%')}
      if(row.watched){Text(row.watchedAt&&row.watchedAt>0?'最近观看 '+new Date(row.watchedAt).toLocaleString():'最近观看时间未知').fontSize(13).width('100%')}
      if(row.rating!==undefined){Text('★ '+collectionSpoilerText(row.rating.toFixed(1),this.hideRating,this.revealed===row.id,true)).fontSize(15).width('100%')}
      if(row.myRating!==undefined){Text('我的评分 '+row.myRating).fontSize(14).width('100%')}
      Text('分集简介').fontWeight(FontWeight.Medium).width('100%')
      Text(row.overview?collectionSpoilerText(row.overview,this.hideTitle&&!row.watched,this.revealed===row.id):'暂无简介').fontSize(14).width('100%')
      Flex({wrap:FlexWrap.Wrap}){
        QuietAction({label:'评分',onTap:()=>{this.onRate(row.id,'第 '+this.season+' 季 · 第 '+row.number+' 集');}})
        QuietAction({label:'评论',onTap:()=>{this.onComments(row.id,row.number);}})
        if(this.tapReveal&&(this.hideTitle||this.hideRating)){QuietAction({label:'点击揭示',onTap:()=>{this.revealed=this.revealed===row.id?0:row.id;}})}
        QuietAction({label:row.watched?'撤销观看':'标记已看',available:this.editable&&!this.busy&&row.eligible!==false,onTap:()=>{this.onToggle(row.id,!row.watched);}})
        if(this.season===0&&row.watched){QuietAction({label:'修改本机观看日期',available:this.editable&&!this.busy&&row.eligible!==false,onTap:()=>{this.onToggle(row.id,true);}})}
      }.width('100%')
      if(this.season===0){Text('特别篇观看记录仅保存在本机，不改变云端观看次数。').fontSize(12).width('100%')}
    }.width('100%').padding(16)}.width('100%').height('100%').backgroundColor($r('app.color.showly_background'))
  }
}
