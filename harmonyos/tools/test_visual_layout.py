#!/usr/bin/env python3
"""Source layout contract, not screenshot or runtime validation."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]/"entry/src/main/ets/pages"
p=(root/"Index.ets").read_text()
row=p.split("  nextProgressCard(row: ProgressRow) {",1)[1].split("  nextShowsView()",1)[0]
assert "posterImage(row.media,80,120)" in row
assert "strokeWidth:4" in row and "maxLines(2)" in row
assert "chooseWatchTime" in row and "markNext(row,at)" in row and "!row.upcoming" in row
assert "viewportChanged" in row and "showProgressActions(row.media)" in row
assert "LazyForEach(this.showRows" in p and "LazyForEach(this.movieRowsSource" in p
assert "progressSearchOpen||this.nextQuery" in p and "progressSearchOpen||this.movieProgressQuery" in p
assert "this.applyDiscoverDraft()" in p and "visualFilterKind" in p
assert "this.toggleWatchMode()" in p and "this.progressOptionsView()" in p
assert "CompactTab" in p and "QuietAction" in p
art=(root/"ArtworkImage.ets").read_text()
assert ".sourceSize(" in art and ".onAreaChange(" in art
for variant in ("base","dark"):
    colors=(root.parents[1]/"resources"/variant/"element"/"color.json").read_text()
    for key in ("showly_background","showly_accent","showly_secondary","showly_line"):
        assert key in colors
print("Visual source layout contracts: progress, controls, virtualization, artwork and theme resources passed")

# Filter UI must be an in-tree sibling, not competing bindSheet attributes.
for state in ("progressOptions","discoverFiltersOpen","collectionOptionsOpen"):
    assert ".bindSheet($$this."+state not in p
assert "Stack({alignContent:Alignment.TopStart})" in p
assert "if(this.visualFilterKind){this.visualFilterLayer()}" in p
assert ".enabled(!this.visualFilterKind&&!this.detailListsOpen)" in p
assert "visualFilterMatches(this.visualFilterKind,this.filterScope,this.visualFilterScope()" in p
assert "this.closeVisualFilters()" in p and "filterDraftToggle" in p
assert "discoverGenreLabel(genre)" in p and "ForEach(DISCOVER_NETWORKS" in p
assert "this.applyDiscoverDraft();this.closeVisualFilters();" in p
assert "this.collectionFilterPanel()" in p
assert "if(this.visualFilterKind){this.closeVisualFilters();return true;}" in p
print("Single root filter layer, scoped dismissal, Chinese discovery labels and existing action wiring passed")

# Calendar and episode contracts: upstream 80x120 poster and compact actions,
# unchanged virtual source, row identity and read/edit guards.
show_calendar=p.split("  calendarView() {",1)[1].split("  private movieSortKey",1)[0]
movie_calendar=p.split("  personalMovieCalendarView() {",1)[1].split("  calendarView() {",1)[0]
assert "posterImage(row.media,80,120)" in show_calendar
assert "posterImage(row.movie.media,80,120)" in movie_calendar
for key in ("calendarPremieres","calendarProtect","this.loadCalendar()","this.calendarEpisodeTitle(row)","this.openDetail(row.media","LazyForEach(this.calendarRows","viewportChanged","this.calendarCurrent()"):
    assert key in show_calendar
for key in ("this.lookupMovieDate(row.movie)","this.openDetail(row.movie.media)","LazyForEach(this.movieCalendarRows","viewportChanged","this.movieCalendarCurrent()"):
    assert key in movie_calendar
episode=(root/"DetailEpisodeList.ets").read_text()
for key in ("LazyForEach(this.source","row.eligible!==false","this.onToggle(row.id,!row.watched)","this.onMarkSeason(this.confirmWatched)","this.onQuickProgress(row.id)","this.onComments(row.id,row.number)","this.onRate(row.id","collectionSpoilerText","strokeWidth:4"):
    assert key in episode
assert "CompactSectionTitle" in p and "this.applyLocalBackup()" in p
print("Calendar row dimensions, episode action guards, compact settings and virtual sources passed")

# Existing detail state owner and scroll anchors survive a presentation-only subpage.
assert "primaryChromeVisible(this.tab,!!this.selectedMedia)" in p
assert "if(this.detailListsOpen&&this.selectedMedia){this.detailListsLayer(this.selectedMedia)}" in p
assert "if(this.detailListsOpen){this.closeDetailLists();return true;}" in p
assert "this.detailListsCurrent()&&this.detailListsKey===_key" in p
assert "this.detailListsCurrent()&&(!this.hasAccount()||!!this.activeCloud())" in p
detail=p.split("  detailPage(item: Media) {",1)[1].split("  @Builder",1)[0]
assert "this.openDetailLists(item)" in detail and "CustomListsPage({" not in detail
settings=p.split("  classifiedSettings(){",1)[1].split("  build() {",1)[0]
for category in ("account","general","appearance","spoilers","playback","backup","about"):
    assert "this.chooseSettingsSection('"+category+"')" in settings
    assert "this.settingsSection==='"+category+"'" in settings
for entry in ("this.applyClient(true)","this.applyClient(false)","this.clearClient()","this.disconnectSyncAccount()","this.navigate('cloud')","this.backupView()","this.updateView()","WatchSettings","this.toggleEpisodeHidden()","this.toggleProgressSpoiler('rating')"):
    assert entry in settings
assert "this.actionEpisode===row.id" in episode and "this.onQuickProgress(row.id)" in episode
print("Detail independent navigation, scoped list membership, settings categories and episode menu contracts passed")

import shutil, subprocess, tempfile
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    shutil.copyfile(root.parent/"model"/"ScreenNavigation.ets",work/"ScreenNavigation.ts")
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","ScreenNavigation.ts"],cwd=work,check=True)
    (work/"screen.cjs").write_text("""
const assert=require('node:assert/strict'),{primaryChromeVisible,detailListCurrent,validSettingsSection}=require('./ScreenNavigation');
for(let i=0;i<100;i++){
 for(const tab of ['progress','discover','library']){
  assert(primaryChromeVisible(tab,false));assert(!primaryChromeVisible(tab,true));
  const scope='account-A:'+tab+':show:'+i;
  assert(detailListCurrent(true,true,true,scope,scope));
  assert(!detailListCurrent(true,true,true,scope,'account-B:'+tab));
  assert(!detailListCurrent(false,true,true,scope,scope));
  assert(!detailListCurrent(true,false,true,scope,scope));
  assert(!detailListCurrent(true,true,false,scope,scope));
 }
 for(const tab of ['search','account','cloud','statistics'])assert(!primaryChromeVisible(tab,false));
}
for(const section of ['menu','account','general','appearance','spoilers','playback','backup','about'])assert(validSettingsSection(section));
assert(!validSettingsSection('unknown'));
console.log('100 route cycles per primary page, detail-list identity/visibility and settings destination validation passed (host)');
""")
    subprocess.run(["node","screen.cjs"],cwd=work,check=True)

# Unified poster surfaces; keep original model sources, read and mutation gates.
discover=p.split("  discoverCard(item: DiscoverItem, gridSlot:string) {",1)[1].split("  discoverFilterSheet()",1)[0]
assert "PosterTile({" in discover and "this.artwork(item.media)" in discover
assert "this.showProgressActions(item.media)" in discover and "this.viewportChanged(" in discover
assert "this.loadDiscover(this.discoverUi.page,true)" in p
search=p.split("  searchView() {",1)[1].split("  visualFilterLayer()",1)[0]
for key in ("posterImage(item,67,100)","LazyForEach(this.searchRows","this.search()","this.add(item)","this.changeSearchOptions(","this.chooseSearchSource(","this.clearSearchHistory()","this.changeMediaIntent(item,'watchlist','yes')","this.canEditLibrary()","viewportChanged"):
    assert key in search
group=p.split("  collectionGroupView(group: CollectionGroup) {",1)[1].split("  private async loadProgress(",1)[0]
for key in ("PosterTile({","this.showProgressActions(row.media)","this.collectionSpoilerDetails(row.media)","this.toggleCollectionLocal(row.media.id)","this.canEditLibrary()","viewportChanged"):
    assert key in group
assert "}.layoutWeight(1).onClick(() => { this.openDetail(row.media); })" not in group
assert "this.progressMenuScope=menuScope;this.progressMenuId='';" in p
tile=(root/"ShowlyVisual.ets").read_text()
assert "export struct PosterTile" in tile and "ratio:2/3,corner:4" in tile
assert "this.captureCollectionView();this.scheduleLazyRows()" in p
print("Shared poster tile, compact search filters, isolated detail taps and collection action contracts passed")

# Build112 retains virtual rows and account-scoped mutation admission.
assert "discoverGridSpan(this.gridWide)" in p and "collectionGridSpan(this.gridWide,this.collectionGrid,this.tabletColumns)" in p
assert "indexOfDependency(id)" in p and "this.gridPendingSlot===slot" in p
assert "this.rememberScroll();this.gridPendingSlot=" in p
assert "LongPressGesture().onAction" in tile and "this.openGridMenu(item.media,'discover')" in discover
assert "this.openGridMenu(row.media,'library')" in group
assert "this.viewportChanged(item.media,0,item.posterUrls,false,'discover','',gridSlot)" in discover
assert "this.viewportChanged(row.media,0,[],false,'library','',group.key)" in group
assert "this.canChangeTitle(item)" in p and "this.joinFollowed(item)" in p
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    shutil.copyfile(root.parent/"model"/"GridLayout.ets",work/"GridLayout.ts")
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","GridLayout.ts"],cwd=work,check=True)
    (work/"grid.cjs").write_text("""
const a=require('node:assert/strict'),g=require('./GridLayout');
a.equal(g.discoverGridSpan(g.wideGrid(599)),3);a.equal(g.discoverGridSpan(g.wideGrid(600)),6);
a.equal(g.collectionGridSpan(false,false,2),1);a.equal(g.collectionGridSpan(true,false,2),2);
a.equal(g.collectionGridSpan(true,false,1),1);a.equal(g.collectionGridSpan(true,false,8),1);
for(let round=0;round<300;round++){
 const ids=Array.from({length:round%2?393:10000},(_,i)=>'show:'+i);
 for(const span of [1,2,3,6]){
  const rows=[];for(let i=0;i<ids.length;i+=span)rows.push(ids.slice(i,i+span));
  a.deepEqual(rows.flat(),ids);
  const last=rows[rows.length-1];a.equal(last.length+g.gridEmptySlots(last.length,span).length,span);
  const anchor=ids[round%ids.length];a(rows[Math.floor(ids.indexOf(anchor)/span)].includes(anchor));
 }
}
console.log('Build112: 300 layout cycles, 393/10k identity coverage, last-row width and tablet choices passed (host model)');
""")
    subprocess.run(["node","grid.cjs"],cwd=work,check=True)

# Exercise the production adapter and dependency index, not an ordinal-only oracle.
assert "new GridScrollRows(" in p and p.count("new GridScrollRows(")==2
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for name in ("ScrollAnchor","RowDependencies","GridLayout"):
        shutil.copyfile(root.parent/"model"/(name+".ets"),work/(name+".ts"))
    subprocess.run(["tsc","--strict","--target","ES2020","--module","commonjs","ScrollAnchor.ts","RowDependencies.ts","GridLayout.ts"],cwd=work,check=True)
    (work/"anchor.cjs").write_text("""
const a=require('node:assert/strict'),{GridScrollRows,captureAnchor,resolveAnchor,ScrollAnchors}=require('./ScrollAnchor'),{RowDependencies}=require('./RowDependencies');
for(let i=0;i<300;i++){
 const ids=Array.from({length:i%2?393:10000},(_,n)=>'show:'+n),deps=new RowDependencies();
 let rows=[];const regroup=(span)=>{rows=[];for(let n=0;n<ids.length;n+=span)rows.push(ids.slice(n,n+span));deps.rebuild(rows.map(r=>r.join(',')),rows);};
 const source=new GridScrollRows(()=>rows.length,n=>rows[n][0],id=>deps.affected([id])[0]??-1);
 regroup(3);const at=1+i%rows.length,scope='account-A:discover';
 const anchor=captureAnchor(scope,source,at,17);
 const store=new ScrollAnchors();store.save('discover',anchor);
 regroup(i%2?6:1);const target=resolveAnchor(anchor,scope,source);
 a(rows[target.index-1].includes(anchor.id));a.equal(target.offset,17);
 a.equal(resolveAnchor(anchor,'account-B:discover',source),undefined);
 a.equal(store.pending('discover','account-B:discover'),undefined);
 a.equal(source.idAt(-1),'');a.equal(source.idAt(rows.length),'');
 a.equal(source.indexOfId(''),-1);
}
console.log('Build112: production GridScrollRows, reverse media identity, offsets and account fences 300 cycles passed');
""")
    subprocess.run(["node","anchor.cjs"],cwd=work,check=True)
