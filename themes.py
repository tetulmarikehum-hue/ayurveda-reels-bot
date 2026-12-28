"""Scene themes: background + prop layout + ambient effect. Props are (file, (x, y), scale).

Free slots (board covers x490-1050, y340-980): left column x<480, right-low x>870 y>1080.
"""
import random

THEMES = {
    "gurukul": dict(bg="gurukul_warm.png", fx="dust_motes_1.png", props=None),  # None = engine default props
    "evening": dict(bg="gurukul_evening.png", fx="fireflies.png", props=[
        ("brass_diya_stand.png", (30, 700), 0.8), ("crescent_moon.png", (330, 560), 0.55), ("kalash.png", (30, 1130), 0.65),
        ("bell_hanging.png", (910, 1060), 0.7), ("rangoli_plate.png", (870, 1290), 0.7), ("mala_beads.png", (330, 1140), 0.5),
        ("flower_garland.png", (440, 280), 0.9)]),
    "garden": dict(bg="garden.png", fx="petals_1.png", props=[
        ("tulsi_pot.png", (30, 1100), 0.85), ("neem_branch.png", (20, 720), 0.8), ("aloe_plant.png", (880, 1290), 0.8),
        ("leaf_sprig_a.png", (930, 1090), 0.9), ("lotus_flower.png", (290, 1280), 0.55), ("leaf_sprig_c.png", (360, 560), 0.6)]),
    "rasoi": dict(bg="rasoi.png", fx="steam_wisps.png", props=[
        ("spice_dabba.png", (30, 1120), 0.8), ("ghee_lota.png", (200, 1130), 0.7), ("honey_jar.png", (920, 1090), 0.7),
        ("charcoal_chulha.png", (860, 1290), 0.75), ("clay_matka.png", (30, 1290), 0.65), ("glass_jars_row.png", (30, 720), 0.9),
        ("hanging_herbs_bunch.png", (400, 250), 0.7)]),
    "aushadhalaya": dict(bg="aushadhalaya.png", fx="golden_sparkle_dust.png", props=[
        ("medicine_bottle_row.png", (30, 1110), 0.9), ("weighing_scale.png", (870, 1080), 0.7), ("pestle_kharal.png", (870, 1290), 0.75),
        ("glass_jars_row.png", (30, 730), 0.9), ("palm_leaf_manuscript.png", (30, 1280), 0.7), ("hanging_herbs_bunch.png", (380, 250), 0.7)]),
    "ghat": dict(bg="ghat.png", fx="petals_2.png", props=[
        ("shankh.png", (30, 1130), 0.7), ("marigold_bowl.png", (880, 1100), 0.8), ("kalash.png", (880, 1290), 0.6),
        ("lotus_flower.png", (30, 720), 0.8), ("sunrise_sun.png", (300, 560), 0.55), ("mala_beads.png", (260, 1140), 0.5)]),
    "monsoon": dict(bg="monsoon.png", fx="petals_3.png", props=[
        ("rain_cloud.png", (260, 600), 0.6), ("tulsi_pot.png", (40, 1110), 0.8), ("leaf_sprig_b.png", (900, 1100), 0.8),
        ("copper_tumbler.png", (880, 1290), 0.7), ("banana_leaf.png", (20, 740), 0.6)]),
    "dawn": dict(bg="dawn.png", fx="golden_sparkle_dust.png", props=[
        ("sunrise_sun.png", (260, 580), 0.55), ("copper_tumbler.png", (40, 1120), 0.7), ("wall_clock.png", (20, 720), 0.6),
        ("sundial.png", (870, 1100), 0.7), ("floor_cushion.png", (860, 1330), 0.7), ("leaf_sprig_a.png", (30, 1290), 0.7)]),
    "manuscript": dict(bg="gurukul_warm.png", fx=None, props=[
        ("palm_leaf_manuscript.png", (30, 1280), 0.72),
    ]),
    "clinical": dict(bg="aushadhalaya.png", fx=None, props=[
        ("pestle_kharal.png", (880, 1295), 0.65),
    ]),
}
THEME_KEYS = list(THEMES)

FORM_THEME = {"asava_arishta": "rasoi", "arka": "ghat", "avaleha": "rasoi", "kvatha": "rasoi", "guggulu": "evening", "ghrita": "rasoi",
              "churna": "aushadhalaya", "taila": "garden", "dravaka": "aushadhalaya", "kshara": "aushadhalaya", "lepa": "garden",
              "vati": "aushadhalaya", "netra": "dawn", "rasa": "evening", "parpati": "evening", "pishti": "aushadhalaya",
              "bhasma": "evening", "mandura": "aushadhalaya", "lauha": "aushadhalaya"}

ART_THEME = {"sunrise": "dawn", "ushapana": "dawn", "dinacharya": "dawn", "moon": "evening", "nidra": "evening", "water": "monsoon",
             "ritucharya": "monsoon", "rasoi": "rasoi", "ahara": "rasoi", "khichdi": "rasoi", "spice_box": "rasoi", "yoga": "ghat",
             "pranayama": "ghat", "abhyanga": "garden", "tulsi": "garden", "neem": "garden", "aloe": "garden", "brahmi": "garden"}


def pick_theme(script: dict, seed: int = 0) -> str:
    t = script.get("theme")
    if t in THEMES:
        return t
    if script.get("kind") == "yog" and script.get("form") in FORM_THEME:
        return FORM_THEME[script["form"]]
    if script.get("board_art") in ART_THEME:
        return ART_THEME[script["board_art"]]
    return random.Random(f"{script.get('id')}{seed}").choice(list(THEMES))
