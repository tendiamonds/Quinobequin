"""The two options for the Upper Charles Forest's signs, by name (Jason, 2026-12-11). Neither
is adopted: both are for discussion. Pages say each by name and refer to each other.

  ZONES: the Numbered Zones Plan, a numbered sign at every intersection, zones lettered by
         place: the trail map, zones.html, owners.html, the PDF maps. It matches the
         temporary signs, and its blazes are the ones on the ground today, so it's the one
         on the interactive map you use in the field, until the forest is reblazed.
  LOOPS: the Blazed Loops Plan, the forest reblazed as loops with signposts like
         Wenakeening Woods': blaze_plan/ and upper_charles_map_plan_11x17.pdf.

ON_MAP: which one the interactive map shows (and comes first on About). To change it,
change ON_MAP and rebuild (build_map.py, and blaze_plan's review.py and owners.py).
"""

ZONES = "Numbered Zones Plan"
LOOPS = "Blazed Loops Plan"
ON_MAP = "ZONES"             # on the interactive map, with the blazes on the ground; shown first


def is_current(which):
    """The one on the interactive map (shown first)"""
    return which == ON_MAP


def status(which):
    """A few words on where the plan stands: neither is adopted"""
    return "an option for discussion"


def name(which):
    return ZONES if which == "ZONES" else LOOPS
