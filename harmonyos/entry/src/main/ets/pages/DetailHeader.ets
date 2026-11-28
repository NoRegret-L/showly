import { ArtworkImage } from './ArtworkImage';
@Component
export struct DetailHeader {
  @Prop title:string='';
  @Prop subtitle:string='';
  @Prop poster:string='';
  @Prop fanart:string='';
  onBack:()=>void=()=>{};
  onPosterFailure:(uri:string)=>void=()=>{};
  onFanartFailure:(uri:string)=>void=()=>{};
  build(){
    Column({space:8}){
      if(this.fanart){
        Stack({alignContent:Alignment.TopStart}){

          ArtworkImage({uri:this.fanart,widthValue:'100%',ratio:16/9,corner:4,onFailure:(uri:string)=>{this.onFanartFailure(uri);}})
          Button('返回').fontSize(12).height(40).margin(8).backgroundColor('#B2000000').fontColor(Color.White).onClick(()=>{this.onBack();})
        }.width('100%')
      }else{
        Button('返回').fontSize(12).height(40).backgroundColor(Color.Transparent).fontColor($r('app.color.showly_text')).onClick(()=>{this.onBack();})
      }
      Row({space:12}){
        ArtworkImage({uri:this.poster,widthValue:92,ratio:2/3,corner:4,onFailure:(uri:string)=>{this.onPosterFailure(uri);}})
        Column({space:6}){
          Text(this.title).fontSize(25).fontWeight(FontWeight.Bold).maxLines(3).textOverflow({overflow:TextOverflow.Ellipsis}).width('100%')
          if(this.subtitle){Text(this.subtitle).fontSize(13).fontColor($r('app.color.showly_secondary')).width('100%')}
        }.layoutWeight(1)
      }.width('100%')
    }.width('100%')
  }
}
