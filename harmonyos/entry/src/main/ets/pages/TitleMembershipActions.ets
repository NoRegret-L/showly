// UI owns only rendering; the parent revalidates the current entity and account on each action.
@Component
export struct TitleMembershipActions {
  @Prop kind:string='';
  @Prop watched:boolean=false;
  @Prop followed:boolean=false;
  @Prop queued:boolean=false;
  @Prop allowed:boolean=false;
  onMovie:()=>void=()=>{};
  onFollow:()=>void=()=>{};
  onQueue:()=>void=()=>{};
  build(){
    Column({space:4}){
      if(this.kind==='movie'){Text(this.watched?'已看':'未看或未确认').fontSize(13).fontColor($r('app.color.showly_secondary')).width('100%')}
      else if(this.kind==='show'){Text(this.followed?'追剧中':'未加入追剧').fontSize(13).fontColor($r('app.color.showly_secondary')).width('100%')}
      Row({space:8}){
        if(this.kind==='movie'){
          Button(this.watched?'撤销已看':'标记已看').height(40).layoutWeight(1).backgroundColor(Color.Transparent).fontColor($r('app.color.showly_accent')).border({width:1,color:$r('app.color.showly_accent')}).enabled(this.allowed).onClick(()=>{this.onMovie();})
        }else if(this.kind==='show'){
          Button(this.followed?'取消追剧':'加入追剧').height(40).layoutWeight(1).backgroundColor($r('app.color.showly_accent')).fontColor($r('app.color.showly_on_accent')).enabled(this.allowed).onClick(()=>{this.onFollow();})
        }
        Button(this.queued?'移出待看':this.followed?'移回待看':'加入待看').height(40).layoutWeight(1).backgroundColor($r('app.color.showly_muted_surface')).fontColor($r('app.color.showly_text')).enabled(this.allowed).onClick(()=>{this.onQueue();})
      }.width('100%')
    }.width('100%')
  }
}
@Component
export struct MediaRecoveryNotice {
  @Prop ready:boolean=false;
  @Prop notice:string='';
  @Prop status:string='';
  @Prop recoverable:boolean=false;
  @Prop available:boolean=false;
  onRecover:()=>void=()=>{};
  build(){
    Column({space:6}){
      if(!this.ready){
        Text(this.notice||'本机收藏待核对，写入已保护。').fontSize(12).width('100%')
        if(this.recoverable){
          Button('重新核对本机收藏').width('100%').enabled(this.available).onClick(()=>{this.onRecover();})
        }
      }else if(this.notice){Text(this.notice).fontSize(12).width('100%')}
      else if(this.status.includes('失败')){Text(this.status).fontSize(12).width('100%')}
    }.width('100%')
  }
}
