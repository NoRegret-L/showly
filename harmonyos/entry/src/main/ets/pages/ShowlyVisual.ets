// Android baseline: 36dp scrollable tabs, 40dp progress actions, 4dp media corners.
@Component
export struct CompactTab {
  @Prop label:string='';
  @Prop selected:boolean=false;
  onSelect:()=>void=()=>{};
  build(){
    Column({space:2}){
      Text(this.label).fontSize(14).fontWeight(this.selected?FontWeight.Medium:FontWeight.Normal)
        .fontColor(this.selected?$r('app.color.showly_accent'):$r('app.color.showly_secondary')).maxLines(1).textOverflow({overflow:TextOverflow.Ellipsis})
      Divider().strokeWidth(2).color(this.selected?$r('app.color.showly_accent'):Color.Transparent)
    }.height(40).width('100%').justifyContent(FlexAlign.Center).accessibilityText(this.label).onClick(()=>{this.onSelect();})
  }
}
@Component
export struct QuietAction {
  @Prop label:string='';
  @Prop available:boolean=true;
  onTap:()=>void=()=>{};
  build(){
    Button(this.label).fontSize(12).height(40).padding({left:8,right:8})
      .backgroundColor(Color.Transparent).fontColor($r('app.color.showly_secondary'))
      .enabled(this.available).accessibilityText(this.label).onClick(()=>{this.onTap();})
  }
}
