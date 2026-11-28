// Presentation-only: preserve accepted upstream filter slugs and selection order.
export function filterDraftToggle(draft:string,value:string):string{
  const values=draft.split(',').filter((part:string)=>!!part);
  return (values.includes(value)?values.filter((part:string)=>part!==value):values.concat([value])).join(',');
}
export function discoverGenreLabel(slug:string):string{
  switch(slug){
    case 'action':return '动作';case 'adventure':return '冒险';case 'animation':return '动画';case 'anime':return '日本动画';
    case 'comedy':return '喜剧';case 'crime':return '犯罪';case 'documentary':return '纪录片';case 'drama':return '剧情';
    case 'fantasy':return '奇幻';case 'history':return '历史';case 'horror':return '恐怖';case 'science-fiction':return '科幻';
    case 'romance':return '爱情';case 'thriller':return '惊悚';case 'war':return '战争';case 'western':return '西部';
    default:return slug;
  }
}
