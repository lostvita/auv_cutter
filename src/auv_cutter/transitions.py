"""Transition metadata definitions."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal


class TransitionCategory(str, Enum):
    dissolve = "dissolve"
    slide = "slide"
    shape = "shape"
    slice = "slice"
    zoom = "zoom"
    switch = "switch"


@dataclass(frozen=True)
class TransitionSpec:
    """Describes how to execute a transition in the engine."""

    mode: Literal["builtin", "expr"] = "builtin"
    xfade_name: str = "fade"
    xfade_expr: str | None = None


@dataclass(frozen=True)
class TransitionMeta:
    id: str
    name: str
    category: TransitionCategory
    spec: TransitionSpec = field(default_factory=TransitionSpec)
    source: str = "builtin"


def _builtin(xfade_name: str) -> TransitionSpec:
    return TransitionSpec(mode="builtin", xfade_name=xfade_name)


def _expr(expr: str, base_name: str = "custom") -> TransitionSpec:
    return TransitionSpec(mode="expr", xfade_name=base_name, xfade_expr=expr)


# ---------------------------------------------------------------------------
# xfade custom expressions for preset transitions
#
# IMPORTANT (FFmpeg xfade internals):
# 1. P goes from 1 -> 0 (NOT 0->1). Use (1-P) as forward progress.
# 2. st()/ld() registers are SHARED across slice threads -- data race!
#    ALL expressions MUST be fully inlined without st()/ld().
# 3. Plane sampling: use not(PLANE)*b0+eq(PLANE,1)*b1+eq(PLANE,2)*b2
#    instead of ifnot(PLANE,...) chains to avoid evaluating b3/a3 on
#    3-plane formats (eager evaluation of all if/ifnot branches).
# ---------------------------------------------------------------------------

# A zooms in (1x->1.5x) while sliding left, revealing B underneath.
# zoom = 1.5-0.5*P, centerX = W*(P-0.5).
_ZOOM_SLIDELEFT_EXPR = (
    "if(between((X-W*(P-0.5))/(1.5-0.5*P)+W/2,0,W-1)"
    "*between((Y-H/2)/(1.5-0.5*P)+H/2,0,H-1),"
    "not(PLANE)*a0((X-W*(P-0.5))/(1.5-0.5*P)+W/2,(Y-H/2)/(1.5-0.5*P)+H/2)"
    "+eq(PLANE,1)*a1((X-W*(P-0.5))/(1.5-0.5*P)+W/2,(Y-H/2)/(1.5-0.5*P)+H/2)"
    "+eq(PLANE,2)*a2((X-W*(P-0.5))/(1.5-0.5*P)+W/2,(Y-H/2)/(1.5-0.5*P)+H/2),"
    "B)"
)

# B splits into 3 vertical columns; each slides from off-screen right to its
# final position with overlapping timing, ease-out curve, and motion blur.
# Timing: t = clip(2*(1-P) - 0.5*c, 0, 1); eased = 1-(1-t)^2 = t*(2-t).
# All shift/blur use (1-t)^2 via pow(1-clip(Z),2) — fast start, gentle stop.
# Blur: 5 trailing samples at X - (base-k*W/8)*(1-t)^2, k=0..4.
_TRI_SLIDE_EXPR = (
    "if("
    "gte(X,2*W/3+W/3*pow(1-clip((1-P)*2-1,0,1),2))"
    "*lt(X,W+W/3*pow(1-clip((1-P)*2-1,0,1),2)),"
    "not(PLANE)*(b0(X-W/3*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b0(X-5*W/24*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b0(X-W/12*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b0(X+W/24*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b0(X+W/6*pow(1-clip((1-P)*2-1,0,1),2),Y))/5"
    "+eq(PLANE,1)*(b1(X-W/3*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b1(X-5*W/24*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b1(X-W/12*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b1(X+W/24*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b1(X+W/6*pow(1-clip((1-P)*2-1,0,1),2),Y))/5"
    "+eq(PLANE,2)*(b2(X-W/3*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b2(X-5*W/24*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b2(X-W/12*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b2(X+W/24*pow(1-clip((1-P)*2-1,0,1),2),Y)"
    "+b2(X+W/6*pow(1-clip((1-P)*2-1,0,1),2),Y))/5"
    ","
    "if("
    "gte(X,W/3+2*W/3*pow(1-clip((1-P)*2-0.5,0,1),2))"
    "*lt(X,2*W/3+2*W/3*pow(1-clip((1-P)*2-0.5,0,1),2)),"
    "not(PLANE)*(b0(X-2*W/3*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b0(X-13*W/24*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b0(X-5*W/12*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b0(X-7*W/24*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b0(X-W/6*pow(1-clip((1-P)*2-0.5,0,1),2),Y))/5"
    "+eq(PLANE,1)*(b1(X-2*W/3*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b1(X-13*W/24*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b1(X-5*W/12*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b1(X-7*W/24*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b1(X-W/6*pow(1-clip((1-P)*2-0.5,0,1),2),Y))/5"
    "+eq(PLANE,2)*(b2(X-2*W/3*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b2(X-13*W/24*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b2(X-5*W/12*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b2(X-7*W/24*pow(1-clip((1-P)*2-0.5,0,1),2),Y)"
    "+b2(X-W/6*pow(1-clip((1-P)*2-0.5,0,1),2),Y))/5"
    ","
    "if("
    "gte(X,W*pow(1-clip((1-P)*2,0,1),2))"
    "*lt(X,W/3+W*pow(1-clip((1-P)*2,0,1),2)),"
    "not(PLANE)*(b0(X-W*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b0(X-7*W/8*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b0(X-3*W/4*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b0(X-5*W/8*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b0(X-W/2*pow(1-clip((1-P)*2,0,1),2),Y))/5"
    "+eq(PLANE,1)*(b1(X-W*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b1(X-7*W/8*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b1(X-3*W/4*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b1(X-5*W/8*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b1(X-W/2*pow(1-clip((1-P)*2,0,1),2),Y))/5"
    "+eq(PLANE,2)*(b2(X-W*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b2(X-7*W/8*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b2(X-3*W/4*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b2(X-5*W/8*pow(1-clip((1-P)*2,0,1),2),Y)"
    "+b2(X-W/2*pow(1-clip((1-P)*2,0,1),2),Y))/5"
    ",A)))"
)

# iPhone-style app switcher: A shrinks+pushes up, B rises from below.
# scaleA = max(0.625+0.375*P, 0.85), centerAY = H*(1.5*P-1)
# scaleB = min(0.85+max(0.3-P,0)*0.5, 1), centerBY = H/2*(1+P)
_APP_SWITCH_EXPR = (
    "if(lt(abs(X-W/2),W*max(0.625+0.375*P,0.85)/2)"
    "*lt(abs(Y-H*(1.5*P-1)),H*max(0.625+0.375*P,0.85)/2),"
    "not(PLANE)*a0((X-W/2)/max(0.625+0.375*P,0.85)+W/2,"
    "(Y-H*(1.5*P-1))/max(0.625+0.375*P,0.85)+H/2)"
    "+eq(PLANE,1)*a1((X-W/2)/max(0.625+0.375*P,0.85)+W/2,"
    "(Y-H*(1.5*P-1))/max(0.625+0.375*P,0.85)+H/2)"
    "+eq(PLANE,2)*a2((X-W/2)/max(0.625+0.375*P,0.85)+W/2,"
    "(Y-H*(1.5*P-1))/max(0.625+0.375*P,0.85)+H/2),"
    "if(lt(abs(X-W/2),W*min(0.85+max(0.3-P,0)*0.5,1)/2)"
    "*lt(abs(Y-H/2*(1+P)),H*min(0.85+max(0.3-P,0)*0.5,1)/2),"
    "not(PLANE)*b0((X-W/2)/min(0.85+max(0.3-P,0)*0.5,1)+W/2,"
    "(Y-H/2*(1+P))/min(0.85+max(0.3-P,0)*0.5,1)+H/2)"
    "+eq(PLANE,1)*b1((X-W/2)/min(0.85+max(0.3-P,0)*0.5,1)+W/2,"
    "(Y-H/2*(1+P))/min(0.85+max(0.3-P,0)*0.5,1)+H/2)"
    "+eq(PLANE,2)*b2((X-W/2)/min(0.85+max(0.3-P,0)*0.5,1)+W/2,"
    "(Y-H/2*(1+P))/min(0.85+max(0.3-P,0)*0.5,1)+H/2),"
    "if(PLANE,128,16)))"
)


# ---------------------------------------------------------------------------
# Transition registry
# ---------------------------------------------------------------------------

TRANSITIONS: dict[str, TransitionMeta] = {
    # --- dissolve ---
    "fade": TransitionMeta(
        id="fade", name="淡入淡出",
        category=TransitionCategory.dissolve, spec=_builtin("fade"),
    ),
    "fadeblack": TransitionMeta(
        id="fadeblack", name="黑场过渡",
        category=TransitionCategory.dissolve, spec=_builtin("fadeblack"),
    ),
    "fadewhite": TransitionMeta(
        id="fadewhite", name="白场过渡",
        category=TransitionCategory.dissolve, spec=_builtin("fadewhite"),
    ),
    "dissolve": TransitionMeta(
        id="dissolve", name="交叉溶解",
        category=TransitionCategory.dissolve, spec=_builtin("dissolve"),
    ),
    "pixelize": TransitionMeta(
        id="pixelize", name="像素化溶解",
        category=TransitionCategory.dissolve, spec=_builtin("pixelize"),
    ),
    # --- slide ---
    "slideleft": TransitionMeta(
        id="slideleft", name="左移滑动",
        category=TransitionCategory.slide, spec=_builtin("slideleft"),
    ),
    "smoothleft": TransitionMeta(
        id="smoothleft", name="平滑左移",
        category=TransitionCategory.slide, spec=_builtin("smoothleft"),
    ),
    # --- shape ---
    "circleopen": TransitionMeta(
        id="circleopen", name="圆盘展开",
        category=TransitionCategory.shape, spec=_builtin("circleopen"),
    ),
    "circleclose": TransitionMeta(
        id="circleclose", name="圆盘收缩",
        category=TransitionCategory.shape, spec=_builtin("circleclose"),
    ),
    # --- slice ---
    "hlslice": TransitionMeta(
        id="hlslice", name="水平左切片",
        category=TransitionCategory.slice, spec=_builtin("hlslice"),
    ),
    "vuslice": TransitionMeta(
        id="vuslice", name="垂直上切片",
        category=TransitionCategory.slice, spec=_builtin("vuslice"),
    ),
    # --- zoom ---
    "zoomin": TransitionMeta(
        id="zoomin", name="放大过渡",
        category=TransitionCategory.zoom, spec=_builtin("zoomin"),
    ),
    # --- expr-based presets ---
    "zoom_slideleft": TransitionMeta(
        id="zoom_slideleft", name="放大左移",
        category=TransitionCategory.zoom,
        spec=_expr(_ZOOM_SLIDELEFT_EXPR),
        source="preset",
    ),
    "tri_slide": TransitionMeta(
        id="tri_slide", name="三屏滑入",
        category=TransitionCategory.slide,
        spec=_expr(_TRI_SLIDE_EXPR),
        source="preset",
    ),
    "app_switch": TransitionMeta(
        id="app_switch", name="iPhone 风格切换",
        category=TransitionCategory.switch,
        spec=_expr(_APP_SWITCH_EXPR),
        source="preset",
    ),
}


def get_transition(name: str) -> TransitionMeta:
    """Look up a transition by ID string. Raises KeyError if not found."""
    if name not in TRANSITIONS:
        valid = ", ".join(TRANSITIONS.keys())
        raise KeyError(f"Unknown transition '{name}'. Valid: {valid}")
    return TRANSITIONS[name]
