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
assert ".enabled(!this.visualFilterKind)" in p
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
