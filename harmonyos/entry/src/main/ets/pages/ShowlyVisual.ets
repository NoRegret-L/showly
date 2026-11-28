import { ArtworkImage } from './ArtworkImage';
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

// Outlined Android-style filter chip. No business state is owned here.
@Component
export struct FilterChip {
  @Prop label:string='';
  @Prop selected:boolean=false;
  @Prop available:boolean=true;
  onSelect:()=>void=()=>{};
  build(){
    Button(this.label).fontSize(12).height(36).margin({right:4,bottom:4}).padding({left:8,right:8})
      .backgroundColor(this.selected?$r('app.color.showly_muted_surface'):Color.Transparent)
      .fontColor(this.selected?$r('app.color.showly_accent'):$r('app.color.showly_secondary'))
      .border({width:1,color:this.selected?$r('app.color.showly_accent'):$r('app.color.showly_line')})
      .enabled(this.available).accessibilityText(this.label).onClick(()=>{this.onSelect();})
  }
}

@Component
export struct CompactSectionTitle{
  @Prop label:string='';
  build(){
    Column({space:8}){
      Divider().color($r('app.color.showly_line'))
      Text(this.label).fontSize(18).fontWeight(FontWeight.Medium).width('100%')
    }.width('100%').padding({top:4})
  }
}

@Component
export struct SettingsEntry{
  @Prop label:string='';
  @Prop subtitle:string='';
  onTap:()=>void=()=>{};
  build(){
    Column({space:6}){
      Row({space:12}){
        Column({space:4}){
          Text(this.label).fontSize(16).fontWeight(FontWeight.Medium).width('100%')
          Text(this.subtitle).fontSize(12).fontColor($r('app.color.showly_secondary')).width('100%')
        }.layoutWeight(1)
        Text('›').fontSize(24).fontColor($r('app.color.showly_secondary'))
      }.width('100%').padding({top:12,bottom:12}).accessibilityText(this.label).onClick(()=>{this.onTap();})
      Divider().color($r('app.color.showly_line'))
    }.width('100%')
  }
}

// Shared visual tile. Parent owns identity, visibility, and business actions.
@Component
export struct PosterTile{
  @Prop uri:string='';
  @Prop title:string='';
  @Prop subtitle:string='';
  onOpen:()=>void=()=>{};
  onMenu:()=>void=()=>{};
  onFailure:(uri:string)=>void=()=>{};
  build(){
    Column({space:4}){
      ArtworkImage({uri:this.uri,widthValue:'100%',ratio:2/3,corner:4,onFailure:(uri:string)=>{this.onFailure(uri);}})
      Text(this.title).fontSize(12).fontWeight(FontWeight.Medium).maxLines(2).textOverflow({overflow:TextOverflow.Ellipsis}).width('100%')
      if(this.subtitle){Text(this.subtitle).fontSize(12).fontColor($r('app.color.showly_secondary')).maxLines(2).textOverflow({overflow:TextOverflow.Ellipsis}).width('100%')}
    }.width('100%').onClick(()=>{this.onOpen();}).gesture(LongPressGesture().onAction(()=>{this.onMenu();}))
  }
}
