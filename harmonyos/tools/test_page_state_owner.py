#!/usr/bin/env python3
"""Page-scoped publication, commit invalidation and cancellation."""
from pathlib import Path
import shutil,subprocess,tempfile
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets"
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for p in (root/"model").glob("*.ets"):
        shutil.copyfile(p,work/(p.stem+".ts"))
    (work/"arkui.d.ts").write_text("""
interface DataChangeListener { onDataReloaded():void; onDataAdd(i:number):void; onDataDelete(i:number):void; onDataMove(i:number,j:number):void; onDataChange(i:number):void; }
interface IDataSource { totalCount():number; getData(i:number):unknown; registerDataChangeListener(l:DataChangeListener):void; unregisterDataChangeListener(l:DataChangeListener):void; }
""")
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","arkui.d.ts","PageStateOwner.ts","CollectionViewOwner.ts","VisualFilters.ts","BrowsePageOwner.ts","PersonalPageOwner.ts"],cwd=work,check=True)
    (work/"test.cjs").write_text("""
const assert=require('node:assert/strict');
const {PageStateOwner,PageWorkSet,PageSortJobs}=require('./PageStateOwner');
const {planListDiff}=require('./ListDiff');
const {DiscoverPageOwner,SearchPageOwner}=require('./BrowsePageOwner');
const {ProgressPageOwner,CollectionPageOwner}=require('./PersonalPageOwner');
const {CollectionViewOwner,COLLECTION_NETWORK_GROUPS,COLLECTION_GENRES,toggleCollectionSelection,CollectionDependencyVersions,CollectionMetadataVersions,CollectionRatingRequest,CollectionRecoveryOwner,emptyCollectionUi,collectionUiNext,collectionSpoilerText,progressRatingSpoilerText,COLLECTION_RECENT_AMOUNTS,validCollectionRecentAmount,collectionEmptyText}=require('./CollectionViewOwner');
const {ConsumerReadFlight}=require('./ReadFlight');
const {visualFilterAllowed,visualFilterMatches,filterDraftToggle,discoverGenreLabel}=require('./VisualFilters');
(async()=>{
 const personal=new ProgressPageOwner(),shows=new CollectionPageOwner(),movies=new CollectionPageOwner();
 const registry=new PageWorkSet();registry.register('show',personal.showRows.work);registry.register('movie',personal.movieRows.work);registry.register('libraryShow',shows.rows.work);registry.register('libraryMovie',movies.rows.work);
 for(const size of [393,10000]){
  const members=Array.from({length:size},(_,i)=>({media:{id:'show:'+i,kind:'show',title:'Title '+i,year:2020,watched:false},watched:false,queued:true}));
  for(let i=0;i<100;i++){
   personal.resetUi();shows.releaseDerived();movies.releaseDerived();
   registry.transition('show','progress:show','account-A');
   const ticket=personal.showRows.work.begin(), unrelated=personal.movieRows.work.begin();
   const initial=personal.snapshot(),movie=initial.movie;
   const summary={key:'scope:'+i,total:size,page:1,pages:1};personal.summary('show',summary);
   assert.strictEqual(personal.snapshot().movie,movie);assert.equal(initial.show.total,0);
   const published=personal.snapshot();personal.summary('show',{...summary});assert.strictEqual(personal.snapshot(),published);
   registry.transition('libraryShow','library:show','account-A');assert(!personal.showRows.work.current(ticket));assert(personal.movieRows.work.current(unrelated));
   const movieUi=movies.snapshot(),prior=shows.snapshot();shows.publish(members,false,'',false);shows.summary(summary);
   assert.strictEqual(movies.snapshot(),movieUi);assert.equal(prior.recent.length,0);
   const stable=shows.snapshot();shows.publish(members,false,'',false);shows.summary({...summary});assert.strictEqual(shows.snapshot(),stable);
   shows.recovery.activate('account-A:show');const retry=shows.recovery.beginRetry('account-A:show');assert(retry);
   shows.releaseDerived();assert(!shows.recovery.current('account-A:show',retry));assert.equal(shows.snapshot().recent.length,0);
   registry.transition('libraryMovie','library:movie','account-B');assert(!personal.movieRows.work.current(unrelated));
  }
 }
 console.log('Build114 personal owners: 393/10k, 200 scope cycles, independent summaries, header publication equality, route cancellation, retry invalidation and account reset passed (host)');
 const discover=new DiscoverPageOwner(),search=new SearchPageOwner();
 for(const size of [393,10000]){
  const feed={fetchedAt:1,items:Array.from({length:size},(_,i)=>({media:{id:'show:'+i,kind:'show',title:'title'+i,year:2020,watched:false},posterUrls:[],posterUri:'',rating:0}))};
  for(let i=0;i<100;i++){
   discover.clearFeed();discover.resetUi();search.resetUi();
   const initial=discover.snapshot();discover.phase(false,'');assert.strictEqual(discover.snapshot(),initial);
   assert(discover.acceptFeed('client-A',feed));assert(!discover.acceptFeed('client-A',feed));
   discover.phase(true,'loading');const pending=discover.snapshot();discover.summary(size,1,1);
   assert.equal(pending.total,0);assert.equal(discover.snapshot().total,size);
   const sr=search.snapshot();search.submit(true,'loading');assert.equal(sr.submitted,false);
   const token=search.generation.begin();search.generation.cancel();assert(!search.generation.current(token));
   const h=search.history.begin();search.history.cancel();assert(!search.history.current(h));
   search.recents(['query']);const snap=search.snapshot();search.recents(['query']);assert.strictEqual(search.snapshot(),snap);
   assert(search.beginLocal());assert(!search.beginLocal());search.finishLocal();assert(search.beginLocal());search.finishLocal();
   search.resetQuery();assert.deepEqual(search.snapshot().recents,['query']);search.resetUi();assert.deepEqual(search.snapshot().recents,[]);
   assert.equal(discover.snapshot().busy,true);
  }
 }
 console.log('Build113 browse owners: 393/10k, 200 cycles, equal snapshot suppression, isolated publication, feed reuse and stale search/history generations passed (host)');
 for(const [kind,tab] of [['progress','progress'],['discover','discover'],['collection','library']]){
  const scope='account-A:'+tab+':show:next:mine';
  assert(visualFilterAllowed(kind,tab,'next','mine'));
  for(let i=0;i<100;i++){
   // Repeated ordinary publication with the same identity must not dismiss.
   assert(visualFilterMatches(kind,scope,scope,true,false,tab,'next','mine'));
   assert(!visualFilterMatches(kind,scope,'account-B:'+tab,true,false,tab,'next','mine'));
   assert(!visualFilterMatches(kind,scope,scope,false,false,tab,'next','mine'));
   assert(!visualFilterMatches(kind,scope,scope,true,true,tab,'next','mine'));
   assert(!visualFilterMatches('',scope,scope,true,false,tab,'next','mine'));
  }
 }
 assert(!visualFilterAllowed('collection','library','next','lists'));
 assert(!visualFilterAllowed('progress','progress','calendar','mine'));
 assert(!visualFilterAllowed('discover','library','next','mine'));
 let draft='drama';const applied=draft;
 draft=filterDraftToggle(draft,'science-fiction');assert.equal(applied,'drama');assert.equal(draft,'drama,science-fiction');
 assert.equal(filterDraftToggle(draft,'science-fiction'),'drama');assert.equal(discoverGenreLabel('science-fiction'),'科幻');
 console.log('Visual filter route/identity fence: 100 rounds per surface, stable publication, dismissal and draft semantics passed (host)');
 for(const size of [393,10000]){
  const ui=emptyCollectionUi();assert.strictEqual(collectionUiNext(ui,ui.recent,false,'',false),ui);
  const changedUi=collectionUiNext(ui,ui.recent,false,'error',true);assert.equal(changedUi.revision,1);assert.equal(ui.error,'');
  assert.equal(collectionSpoilerText('a b',true,false),'• •');
  assert.equal(collectionSpoilerText('8.1',true,false,true),'•.•');
  assert.equal(collectionSpoilerText('8.1',true,true,true),'8.1');
  assert.equal(progressRatingSpoilerText('rating',false,false,8.1,9,true,false),'•.•');
  assert.equal(progressRatingSpoilerText('rating',false,false,8.1,9,true,true),'8.1');
  assert.equal(progressRatingSpoilerText('rating',false,false,8.1,9,false,false),'8.1');
  assert.equal(progressRatingSpoilerText('userRating',false,false,8.1,9,true,false),'9');
  assert.equal(progressRatingSpoilerText('title',false,false,8.1,9,false,false),'');
  assert.equal(progressRatingSpoilerText('rating',true,false,8.1,9,false,true),'');
  assert.equal(progressRatingSpoilerText('rating',false,true,8.1,9,false,true),'');
  assert.equal(progressRatingSpoilerText('rating',false,false,NaN,9,false,false),'');
  assert.equal(progressRatingSpoilerText('userRating',false,false,8.1,undefined,false,false),'');
  const showRecovery=new CollectionRecoveryOwner(),movieRecovery=new CollectionRecoveryOwner();
  showRecovery.activate('A:show');movieRecovery.activate('A:movie');
  for(let i=0;i<100;i++){
    showRecovery.fail('key'+i,'failure');
    assert(showRecovery.blocked('key'+i));assert(!movieRecovery.blocked('key'+i));
    const ticket=showRecovery.beginRetry('A:show');assert(ticket);
    assert.equal(showRecovery.beginRetry('A:show'),0);
    assert(showRecovery.requestFull('A:show',ticket));assert(showRecovery.needsFull());
    assert(showRecovery.finishRetry('A:show',ticket));showRecovery.published();
    assert(!showRecovery.needsFull());assert.equal(movieRecovery.snapshot().revision,1);
  }
  const stale=showRecovery.beginRetry('A:show');showRecovery.activate('B:show');
  assert(!showRecovery.requestFull('A:show',stale));assert(!showRecovery.finishRetry('A:show',stale));
  const snapshot=showRecovery.snapshot();snapshot.error='external';assert.equal(showRecovery.snapshot().error,'');
  console.log(size+' collection recovery: 100 isolated retries, stale account rejection, snapshot isolation passed');
  const deps=new CollectionDependencyVersions(),meta=new CollectionMetadataVersions();
  const options={sort:'title',descending:true,genres:[],networks:[],upcoming:'all'};
  const ratingOptions={...options,sort:'rating'},ratingKey=meta.key('show',ratingOptions,'mine');
  const titleKey=meta.key('show',options,'mine'),movieKey=meta.key('movie',ratingOptions,'mine');
  for(let i=0;i<100;i++){
    deps.observe(['show:'+i],false);
    const before={genres:['drama'],network:'HBO',release:'2026-01-01',rating:i,runtime:40};
    meta.changed('show:'+i,before,{...before,rating:i+1});
    assert.equal(meta.key('show',options,'mine'),titleKey);
    assert.equal(meta.key('movie',ratingOptions,'mine'),movieKey);
  }
  assert.equal(deps.business('show'),100);assert.equal(deps.business('movie'),0);
  assert.notEqual(meta.key('show',ratingOptions,'mine'),ratingKey);
  deps.observe([],true);assert.equal(deps.business('movie'),1);
  const showRead=new CollectionRatingRequest(),movieRead=new CollectionRatingRequest();
  const staleRatingTicket=showRead.begin('account-A'),movieTicket=movieRead.begin('account-A');
  assert.equal(showRead.begin('account-A'),0);
  showRead.reset();const newRatingTicket=showRead.begin('account-B');
  assert(!showRead.finish(staleRatingTicket));assert(showRead.current(newRatingTicket));assert(movieRead.current(movieTicket));
  assert(showRead.finish(newRatingTicket));assert(movieRead.finish(movieTicket));
  assert.deepEqual(COLLECTION_RECENT_AMOUNTS,[0,2,4,6,8]);assert(!validCollectionRecentAmount(5));
  assert.notEqual(collectionEmptyText(true,'mine'),collectionEmptyText(false,'mine'));
  console.log(size+' collection dependencies: 100 cross-kind commits, field-specific metadata keys, independent stale rating tickets, recents and empty states passed');
  const showView=new CollectionViewOwner(),movieView=new CollectionViewOwner();
  for(let i=0;i<100;i++){
   assert(showView.update('queue','show '+i,'watching',false,true));
   assert(!showView.update('queue','show '+i,'watching',false,true));
   assert.equal(movieView.snapshot().revision,0);
   const snap=showView.snapshot();snap.query='mutated';assert.equal(showView.snapshot().query,'show '+i);
  }
  assert.equal(showView.snapshot().revision,100);showView.clear();assert.equal(showView.snapshot().query,'');
  const hbo=COLLECTION_NETWORK_GROUPS.find(x=>x.name==='HBO');assert(hbo.channels.includes('Max'));
  assert.deepEqual(toggleCollectionSelection(['custom'],hbo.channels),['custom',...hbo.channels]);
  assert.deepEqual(toggleCollectionSelection(['custom',...hbo.channels],hbo.channels),['custom']);
  assert.equal(COLLECTION_GENRES.length,16);
  console.log(size+' collection view: 100 independent state transitions, snapshot copies, exact network group selection passed');
  const pages=new PageWorkSet(),owners=new Map();
  for(const page of ['show','movie','calendar','movieCalendar','libraryShow','libraryMovie','discover','search']){
   const owner=new PageStateOwner(row=>[row.id]);owners.set(page,owner);pages.register(page,owner.work);
  }
  const show=owners.get('show'),movie=owners.get('movie'),jobs=new PageSortJobs(pages);
  const collectionPages=new PageWorkSet(),collectionJobs=new PageSortJobs(collectionPages);
  const showLibrary=new PageStateOwner(row=>[row.id]),movieLibrary=new PageStateOwner(row=>[row.id]);
  collectionPages.register('libraryShow',showLibrary.work);collectionPages.register('libraryMovie',movieLibrary.work);
  showLibrary.activate('account-A:show');movieLibrary.activate('account-A:movie');
  const showData=Array.from({length:size},(_,i)=>({id:'show:'+i,value:i}));
  const movieData=Array.from({length:size},(_,i)=>({id:'movie:'+i,value:i}));
  showLibrary.replace(showData,showData.map(x=>x.id),showData.map(x=>String(x.value)));
  movieLibrary.replace(movieData,movieData.map(x=>x.id),movieData.map(x=>String(x.value)));
  const movieVersion=movieLibrary.publicationVersion(),movieRow=movieLibrary.getData(0);
  const movieLibraryTicket=movieLibrary.work.begin();
  const movieLibraryJob=collectionJobs.begin('collection-movie','sort');
  for(let i=0;i<100;i++){
   const ticket=showLibrary.work.begin();
   collectionPages.observe('collection:'+i,['show:'+i],false);
   assert(!showLibrary.work.current(ticket));assert(movieLibrary.work.current(movieLibraryTicket));
   assert(collectionJobs.current('collection-movie',movieLibraryJob));
   assert(showLibrary.patchRow('show:'+i,{id:'show:'+i,value:size+i},String(size+i)));
   assert.equal(movieLibrary.publicationVersion(),movieVersion);
   assert.equal(movieLibrary.getData(0),movieRow);
  }
  assert.equal(movieLibrary.work.snapshot().dependencyVersion,0);
  collectionPages.observe('unknown',[],true);assert(!movieLibrary.work.current(movieLibraryTicket));assert(!collectionJobs.current('collection-movie',movieLibraryJob));
  collectionPages.reset();
  collectionPages.transition('libraryShow','library:show','account-A');
  const oldShow=showLibrary.work.begin(),showSort=collectionJobs.begin('collection-show','sort');
  const retainedMovie=movieLibrary.work.begin();
  collectionPages.transition('libraryMovie','library:movie','account-A');
  assert(!showLibrary.work.current(oldShow));assert(!collectionJobs.current('collection-show',showSort));
  assert(movieLibrary.work.current(retainedMovie));
  showLibrary.memo.put('scope',showData,1,1000);
  movieLibrary.memo.put('scope',movieData,1,1000);
  showLibrary.memo.clear();showLibrary.allMemo.clear();showLibrary.replace([],[],[]);
  assert.equal(showLibrary.totalCount(),0);assert.equal(movieLibrary.totalCount(),size);
  assert.equal(showLibrary.memo.get('scope',2),undefined);
  assert.equal(movieLibrary.memo.get('scope',2),movieData);
  collectionPages.transition('libraryMovie','library:movie','account-B');
  assert(!movieLibrary.work.current(retainedMovie));
  movieLibrary.activate('account-B:movie');assert.equal(movieLibrary.totalCount(),0);
  console.log(size+' collection owners: 100 scoped commits, zero cross-kind publications, independent sort cancellation, derived cache release and account scope passed');
  const rows=Array.from({length:size},(_,i)=>({id:'show:'+i,value:0}));
  const ids=rows.map(x=>x.id),keys=rows.map(x=>String(x.value));
  show.activate('A');show.replace(rows,ids,keys);
  const version=show.publicationVersion(),old=show.getData(1),unrelated=movie.work.begin();
  for(let i=0;i<100;i++){
   const ticket=show.work.begin();
   const token=jobs.begin('show-query','q'+i);assert(token);assert.equal(jobs.begin('show-query','q'+i),0);
   pages.observe('A:'+i,['show:0'],false);
   pages.observe('A:'+i,['show:0'],false);
   assert(!show.work.current(ticket));assert(!jobs.current('show-query',token));
   assert(movie.work.current(unrelated));
   assert(show.patchRow('show:0',{id:'show:0',value:i+1},String(i+1)));
   assert.equal(show.getData(1),old);
  }
  assert.equal(show.work.snapshot().dependencyVersion,100);
  assert.equal(movie.work.snapshot().dependencyVersion,0);
  assert.equal(show.publicationVersion()-version,100);
  assert.equal(movie.work.snapshot().starts,1);
  let visible={key:'',total:0,page:1,pages:1};
  const next={key:'A',total:size,page:1,pages:1};
  assert(show.work.publishSummary(next,visible));visible=next;
  assert(!show.work.publishSummary(next,visible));
  show.work.readSummary().total=0;
  assert.equal(show.work.readSummary().total,size);
  for(let i=0;i<100;i++){
   const before=show.work.begin();
   const oldJob=jobs.begin('show-query','switch'+i);
   pages.reset();show.activate('account:'+i);
   assert(!show.work.current(before));assert(!jobs.current('show-query',oldJob));
   const newJob=jobs.begin('show-query','switch'+i);
   assert(newJob!==oldJob);assert(!jobs.finish('show-query',oldJob));assert(jobs.finish('show-query',newJob));
  }
  // Route transitions cancel outgoing work, not unrelated owners.
  pages.transition('show','show:next','account-A');
  const third=owners.get('discover'),thirdTicket=third.work.begin();
  const thirdRead=third.work.remote.begin('feed');
  const thirdJob=jobs.begin('discover','feed-sort');
  const baseline=third.work.snapshot().revision;
  let switches=0;
  for(let i=0;i<100;i++){
   const from=i%2===0?'show':'movie',to=i%2===0?'movie':'show';
   const outgoing=owners.get(from),ticket=outgoing.work.begin(),read=outgoing.work.remote.begin('request:'+i);
   pages.transition(to,to+':next','account-A');switches++;
   assert(!outgoing.work.current(ticket));assert(read.cancelled());
   assert(third.work.current(thirdTicket));assert(third.work.remote.current(thirdRead));assert(jobs.current('discover',thirdJob));
  }
  assert.equal(switches,100);assert.equal(third.work.snapshot().revision,baseline);
  const lane=third.work.remote,readState=lane.snapshot();
  assert.equal(lane.begin('feed'),undefined);assert.equal(lane.snapshot().starts,readState.starts);
  assert.equal(lane.snapshot().joins,readState.joins+1);
  readState.loading=false;assert(lane.snapshot().loading);
  const transport=new ConsumerReadFlight();let completeRead,network=0;
  const first=transport.run('shared',()=>{network++;return new Promise(resolve=>{completeRead=resolve;});},thirdRead);
  const secondLane=movie.work.remote,secondRead=secondLane.begin('shared');
  const second=transport.run('shared',()=>{network++;return Promise.resolve(0);},secondRead);
  await Promise.resolve();assert.equal(network,1);
  const firstRejected=assert.rejects(first);lane.cancel();await firstRejected;
  completeRead(size);assert.equal(await second,size);
  assert(!lane.finish(thirdRead,'stale'));assert(secondLane.finish(secondRead));
  pages.resetDisplay();assert(!third.work.current(thirdTicket));assert(secondLane.current(secondRead));
  const beforeAccount=third.work.begin(),beforeAccountJob=jobs.begin('discover','before-account');
  pages.transition('show','show:next','account-B');assert(!third.work.current(beforeAccount));assert(!jobs.current('discover',beforeAccountJob));assert(!jobs.current('discover',thirdJob));
  assert(secondRead.cancelled());assert.equal(lane.snapshot().loading,false);
  const hidden=show.work.remote.begin('hidden');pages.transition('','','account-B');assert(hidden.cancelled());
  show.activate('B');show.replace(rows,ids,keys);
  let complete;
  const pending=show.submit(rows.slice().reverse(),ids.slice().reverse(),keys.slice().reverse(),input=>new Promise(resolve=>{complete=()=>resolve(planListDiff(input));}),()=>true);
  show.activate('C');complete();assert.equal(await pending,false);assert.equal(show.totalCount(),0);
 }
 console.log('393/10k lifecycle: 100 scoped route switches, zero unrelated invalidations, duplicate read suppression, shared transport cancellation, stale read rejection and account/hide reset passed');
 console.log('393/10k page owners: 100 scoped commits, zero unrelated movie invalidations, exact row patches, duplicate suppression, 100 account/route cancellations, stale list rejection passed');
})().catch(e=>{console.error(e);process.exit(1)});
""")
    subprocess.run(["node","test.cjs"],cwd=work,check=True)
page=(root/"pages"/"Index.ets").read_text()
personal=(root/"model"/"PersonalPageOwner.ets").read_text()
assert page.count("new PageStateOwner<")==5 and personal.count("new PageStateOwner<")==3
assert page.count("new CollectionPageOwner()")==2 # two independent collection sources
assert "this.pageWorks.observe(" in page
assert "work.current(ticket)" in page
assert "this.activePresentationRoute()" in page
assert "this.showRows.work.publishSummary(" in page
assert "await store.saveReadCheckpoints(account.uuid, result.matches)" in page
assert "await readSyncAccount(session)" in page and "await readActivity(session)" in page
print("Page state ownership integration and sync guards passed")

# ArkTS requires a common nominal type across the owner and observed state.
assert "interface DisplaySummary" not in page
assert page.count("Summary: PageSummary =")==1
assert "@State progressUi:ProgressPageSnapshot" in page and "@State collectionUi:CollectionPageSnapshot" in page
assert page.count("const summary: PageSummary =")==4

assert "this.pageWorks.transition(this.pageOwnerSlot(),route,account)" in page
assert "this.activePageWork()?.changePresentation(route)" in page
assert "this.searchRows.work.remote" in page and "this.searchRows.work.local" in page
assert "this.discoverRows.work.remote" in page and "this.calendarRows.work.hydrate" in page
assert "this.viewport.clear(); this.sortJobs.clear(); this.viewportRouteKey" not in page

assert "this.pageWorks.resetDisplay();" in page

assert "pages.register('libraryShow',this.showCollectionRowsSource.work)" in page
assert "pages.register('libraryMovie',this.movieCollectionRowsSource.work)" in page
assert "LazyForEach(this.showCollectionRowsSource" in page and "LazyForEach(this.movieCollectionRowsSource" in page
assert "this.releaseCollectionOwner(this.mediaMode==='movie'?'show':'movie')" in page

assert "this.captureCollectionView();" in page and "this.restoreCollectionView();" in page
assert "COLLECTION_NETWORK_GROUPS" in page and "COLLECTION_GENRES" in page
assert "if(this.collectionSearchOpen || this.collectionQuery.length>0)" in page
assert "ratio:16/9" in page and "this.recentFanartVisible(" in page

assert "this.collectionDependencies.observe(" in page
assert "this.collectionMetadata.changed(row.id,prior?.collection,row.collection)" in page
assert "this.collectionMetadataKey()" in page
# Runtime safety: never attach an overlay to a recyclable collection header.
# Root-mounted sheet is the replacement for the old inline panel. Keep the
# explicit activation, scope/route checks, and closure semantics under test.
controls=page.split("  collectionRuleControls() {",1)[1].split("  collectionFilterSheet(){",1)[0]
sheet=page.split("  collectionFilterSheet(){",1)[1].split("  collectionFilterPanel(){",1)[0]
assert ".bindSheet(" not in controls and "this.collectionFilterPanel()" not in controls
assert "this.openVisualFilter('collection')" in controls
assert "this.visualFilterCurrent()&&this.tab==='library'&&this.collectionFilter!=='lists'" in sheet
assert "this.collectionFilterPanel()" in sheet
assert ".bindSheet($$this.collectionOptionsOpen" not in page
assert "if(this.visualFilterKind){this.visualFilterLayer()}" in page
assert "visualFilterMatches(this.visualFilterKind,this.filterScope,this.visualFilterScope()" in page
assert "this.filterScope=scope;this.visualFilterKind=kind" in page
assert "this.tab === 'library' && value !== 'library'" in page
assert "this.visualFilterKind='';this.filterScope='';" in page
assert "this.closeVisualFilters();" in page.split("  private navigate(value: string): void {",1)[1].split("  }",1)[0]
assert "this.closeVisualFilters();" in page.split("  onPageHide(): void {",1)[1].split("  }",1)[0]
assert "this.settings.loadCollectionRecentAmount()" in page
assert "this.showRatingRequest.finish(ticket)" in page and "this.movieRatingRequest.finish(ticket)" in page

# Collection render must consume published snapshots, not mutate business caches.
collection_view=page.split("  collectionView() {",1)[1].split("  collectionSortButton(",1)[0]
assert "this.recentCollectionRows()" not in collection_view
assert "this.personalLibrary()" not in collection_view
assert "ForEach(this.collectionUi.recent," in collection_view
assert "this.publishCollectionHeader();" in page
assert "this.updateLazyRows().catch(" in page
sort=page.split("  private async runCollectionSort(",1)[1].split("  private collectionEntries()",1)[0]
assert "throw new Error" not in sort
assert "this.reportCollectionFailure(key,'排序',error as Error)" in sort
assert "!this.collectionRecovery().blocked(key)" in sort
assert "this.retryCollectionDisplay();" in collection_view

assert "private get collectionRowsSource" not in page
assert "private get collectionItemsMemo" not in page
assert "private async retryCollectionDisplay()" in page
assert "owner.requestFull(scope,token)" in page
assert "projectCollection(candidates,options,this.collectionFilter,this.collectionQuery,now)" in page
assert "this.collectionStage='列表发布'" in page
updates=(root/"data"/"ReleaseUpdates.ets").read_text()
assert "url: 'https://tvv.tw/' + hap.browser_download_url" in updates
assert "directUrl:hap.browser_download_url" in updates
assert "asset.browser_download_url === prefix + hapName" in updates
assert "this.availableUpdate?.directUrl" in page

assert "const recovery=this.collectionRecovery();recovery.activate(this.collectionRecoveryScope());" in page
assert "this.collectionRecoveryScope()!==scope" in page
assert "prepared.slice(i,i+step)" in page
assert "this.collectionStatusLabel()" in page
assert "LoadingProgress().width(24).height(24)" in page

assert "this.collectionUi:CollectionUiSnapshot" not in page # state is declared without this
assert "@State collectionUi:CollectionPageSnapshot" in page
assert "this.collectionRecoveryScope()===scope" in page
fanart=(root/"data"/"CollectionFanart.ets").read_text()
assert "signal,'fanart'" in fanart and "settings?.loadFanartUrls(item.id)" in fanart
assert "await cachedPoster(dir,item,urls,signal,'fanart')" in fanart
assert "this.collectionSpoilerDetails(row.media)" in page

assert "if(!this.progressTapReveal){return;}" in (root/"pages/Index.ets").read_text()
assert "JSON.stringify([this.currentProgressScope(),row.media.id,row.episode.id,field])" in (root/"pages/Index.ets").read_text()
print("Progress rating visibility, masking, reveal and account-scoped reveal wiring passed")

assert "@State discoverUi:DiscoverUiSnapshot" in page and "@State searchUi:SearchUiSnapshot" in page
assert "if(!consumer){return;}" in page and "lane.begin(JSON.stringify([scope,client,query]))" in page
assert "this.searchOwner.beginLocal()" in page and "this.searchOwner.finishLocal()" in page
assert "this.discoverOwner.acceptFeed(key,feed)" in page and "if(!accepted){this.refreshSearchLocal();}" in page
assert "this.searchHistoryGeneration.cancel();this.invalidateSearchLocal();" in page
assert "private onDiscoverViewChanged(): void { if (this.pageVisible && !this.selectedMedia && this.tab==='discover') { this.requestPresentation(); } }" in page

assert "this.progressOwner.summary('show',summary)" in page and "this.progressOwner.summary('movie',summary)" in page
assert "this.collectionPageOwner().summary(summary)" in page
assert "this.showCollectionOwner.releaseDerived()" in page and "this.movieCollectionOwner.releaseDerived()" in page
assert "this.activePresentationRoute()!==this.presentationRoute" in page and "this.refreshPersonalView();" in page
