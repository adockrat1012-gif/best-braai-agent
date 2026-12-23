"""Makes sure no caption, headline or tip is ever posted twice.

Everything already posted lives in posts/*/post.json. For each new post we first use
the topic's own hand-written lines that haven't been used yet. When those run out we
build a new caption from the phrase banks below (opener + middle + question), which
gives thousands of combinations, and still check it was never posted before.
"""
import json
import random
from pathlib import Path

POSTS = Path(__file__).resolve().parent.parent / "posts"

OPENERS = {
    "friday": ["Happy Friday, Mzansi! 🔥", "It's Friday! 🙌", "Friday is here! 🎉", "TGIF, braai people! 🔥",
               "Weekend mode: ON 😎", "Friday feeling! 🔥", "Clock out, fire up! 🔥", "The weekend starts now! 🙌",
               "Friday vibes only 🔥", "Hello weekend! 👋🔥", "Made it to Friday! 💪", "Friday = fire day 🔥",
               "Bring on the weekend! 🎉", "Friday night, fire night 🔥", "Work's done, fire's on! 🔥"],
    "saturday": ["Happy Saturday! ☀️", "Saturday is braai day! 🔥", "Lekker Saturday, Mzansi! 🔥",
                 "Saturday sorted! 🙌", "It's Saturday! 🔥", "Weekend braai time! 🔥", "Good morning, Saturday! ☀️",
                 "Saturday fire, Saturday vibes 🔥", "No alarms, just coals today 😄", "Saturday plans? Braai. 🔥",
                 "Rise and braai! ☀️🔥", "Saturday is for the grid 🔥", "Match day and braai day! 🏉🔥",
                 "Saturday called. It wants a braai 😄", "Big Saturday braai energy 🔥"],
    "sunday": ["Sunday Funday! ☀️🔥", "Happy Sunday, Mzansi! ☀️", "Sunday = braai day 🔥", "Lazy Sunday vibes 😎",
               "Sunday sorted 🙌", "It's Sunday Funday! 🎉", "Slow Sunday, slow coals 🔥",
               "Sunday family braai time! 👨‍👩‍👧‍👦", "Sunday lunch is on the coals 🔥",
               "Good food, good people, Sunday 🔥", "Sunday Funday is braai day! 🔥", "Happy Sunday Funday! 🎉",
               "Sunday is for family and fire 🔥", "One more braai before Monday! 😄", "Sunday, sunshine, smoke ☀️"],
    "festive": ["Happy holidays, Mzansi! 🎄🔥", "Festive season braai time! 🎉", "Holiday vibes 🎄☀️",
                "Season's greetings from our fire to yours 🔥", "The festive season is here! 🎄",
                "Holiday mode: ON 😎🎄", "Festive fires burning bright 🔥🎆", "It's the holidays! 🎉🔥",
                "Merry festive season, Mzansi! 🎄", "Holiday braai o'clock! 🔥", "Lekker holidays! ☀️🔥",
                "Festive feasting time! 🍖🎄"],
    "default": ["Mid-week braai? Why not! 🔥", "Who says braai is only for weekends? 🔥", "Hot coals, good times 🔥",
                "Braai o'clock! 🔥", "Lekker day for a braai ☀️", "Light it up! 🔥", "Fire's going! 🔥",
                "Nothing beats a braai 🔥", "Mzansi loves a braai 🇿🇦🔥", "Time to fire up the braai! 🔥",
                "Braai weather alert! ☀️", "Coals are calling 🔥", "Any day is braai day 🔥",
                "Craving that braai flavour? 🤤", "Here's your sign to braai tonight 🔥"],
}

MIDDLES = [
    "Grab your charcoal and briquettes and get the fire going.",
    "Good coals make good food, so start the fire early.",
    "Wors, chops and a cold drink: that's the plan.",
    "Briquettes give you long, steady heat for the big cuts.",
    "Charcoal gets hot fast, perfect for a quick steak.",
    "Get the family together and light the fire.",
    "The best conversations happen around the braai.",
    "Give the coals time to turn white before the meat goes on.",
    "A lekker braai doesn't need a reason.",
    "Steak, sosaties or chicken: the fire is ready.",
    "Keep an extra bag of briquettes so the fire never runs out.",
    "Fire up early and enjoy the long evening.",
    "Low and slow or hot and quick, we've got the fuel.",
    "Nothing brings people together like a braai.",
    "Mielies, wors and a sunset. Simple.",
    "Chops on the grid, music on, feet up.",
    "The smell of a braai is the best invitation.",
    "Let the coals do the work while you relax.",
    "Don't rush it: glowing coals, not flames.",
    "Every braai master needs good fuel.",
    "Bring the tongs, we'll bring the fire.",
    "Pap, wors and gravy on the side. Lekker!",
    "Friends, family and a fire. That's the recipe.",
    "Make it a proper braai, not just a quick bite.",
    "Good charcoal means less smoke and more flavour.",
    "A full bag of briquettes is a happy braai.",
    "Turn the meat less, enjoy the fire more.",
    "The braai is where the stories get told.",
    "Whatever is on your grid, do it over real coals.",
    "Make memories around the fire.",
    "Season the meat, light the coals, call the neighbours.",
    "Marinate tonight, braai tomorrow. Plan ahead!",
    "A braai is the South African way to say 'welcome'.",
    "The secret ingredient is always a good fire.",
    "Sun's out, coals out.",
    "Leave the oven off and cook outside today.",
    "Rest your steak for five minutes. Trust the process.",
    "Spread the coals evenly for an even cook.",
    "Keep one side hot and one side cooler for full control.",
    "Charcoal for the sear, briquettes for the long haul.",
]

QUESTIONS = [
    "What's on your grid today?", "Who's on tong duty?", "Steak or chops?", "Wors or chicken? Vote below 👇",
    "Who's coming over?", "Tag your braai buddy 👇", "What's your secret marinade?",
    "Charcoal or briquettes: which is your favourite?", "What's your must-have braai side?",
    "How do you like your steak?", "Who makes the best braaibroodjies in your family?",
    "Drop a 🔥 if you're braaing today!", "Where's your favourite braai spot?", "Pap or potato salad?",
    "Sosaties or ribs?", "Who's the braai master in your crew?", "What time does your fire go on?",
    "Sauce on or sauce off?", "Lamb or beef?", "Tell us your best braai tip 👇",
    "Show us your braai in the comments 📸", "What's the perfect braai drink?",
    "Garlic bread or braaibroodjies?", "Spicy or mild?",
    "Who always arrives just when the meat is done? 😂", "Rare, medium or well done?",
    "What's the first thing on your grid?", "Who's bringing the salads?",
]

HEAD_A = ["Lekker", "Hot", "Happy", "Proper", "Big", "Sunny", "Smoky", "Golden", "Glowing", "Sizzling",
          "Perfect", "Easy", "Classic", "Real", "Epic"]
HEAD_B = ["braai day", "coals", "braai time", "fire time", "braai vibes", "grid goals", "braai plans",
          "braai weather", "fire night", "braai session", "braai feast", "braai mood"]

SUBS = ["Fire up, Mzansi", "Coals ready, grid ready", "Good fuel, good food", "Bring the tongs",
        "Real coals, real flavour", "Light it and enjoy", "Made for the braai", "Your fire, your way",
        "Gather round the fire", "Hot coals, cold drinks", "Braai the South African way",
        "Steady heat, great food", "Every braai needs good coals", "Smoke, sizzle, smile",
        "Start the fire early", "Good times on the grid", "From the coals to the table",
        "Long-burning, steady heat", "The fire brings everyone", "Braai like you mean it"]

TIPS = [
    "Light the fire 45 minutes before you want to eat.",
    "Wait for white ash on the coals before the meat goes on.",
    "Salt the steak just before it hits the grid.",
    "Pat the meat dry for a better sear.",
    "Use tongs, not a fork, so the juices stay in.",
    "Rest steak 5 minutes before you cut it.",
    "Build a hot side and a cool side on your braai.",
    "Briquettes keep steady heat for slow cooks like ribs.",
    "Charcoal lights fast: perfect for a quick weekday braai.",
    "Use a chimney starter: coals ready in 20 minutes.",
    "Oil the grid, not the meat, so it doesn't stick.",
    "Keep a spray bottle of water close for flare-ups.",
    "Close the lid of a kettle braai to bake and smoke.",
    "Thick chops? Sear hot, then move to the cooler side.",
    "Store charcoal and briquettes in a dry place.",
    "Add fresh briquettes to the edge so the heat never drops.",
    "Baste chicken only in the last 10 minutes so it doesn't burn.",
    "Bring meat to room temperature before you braai it.",
    "Clean the grid while it's hot with a wire brush.",
    "Spread the coals in one even layer for even cooking.",
    "Boerewors: no pricking, turn it only once or twice.",
    "Lamb chops: fat side to the coals first for crispy edges.",
    "Chicken: bone side down first, then flip.",
    "Sosaties: soak wooden skewers 30 minutes first.",
    "Mielies: braai in the husk for a juicy, smoky cob.",
    "Fish: skin side down and flip only once.",
    "Snoek: baste with apricot jam and butter.",
    "Ribs: low heat and plenty of basting.",
    "Braaibroodjies go on the dying coals at the end.",
    "Toast the rolls on the grid for 30 seconds.",
    "Pineapple on the coals makes a quick dessert.",
    "Marshmallows love the last gentle coals.",
    "Banana and chocolate in foil: easy braai dessert.",
    "Potatoes in foil go straight into the coals.",
    "Butternut in foil with butter and cinnamon: lekker!",
    "Garlic bread in foil: 10 minutes on the side.",
    "Halloumi on the grid: 2 minutes a side.",
    "Mushrooms with garlic butter: braai them whole.",
    "Onions in foil turn sweet on the coals.",
    "T-bone: keep the fillet side away from the hottest coals.",
    "Ribeye: high heat, 3 to 4 minutes a side for medium-rare.",
    "Rump: slice against the grain after resting.",
    "Burgers: press a dent in the middle so they stay flat.",
    "Burgers: flip once, never press the juice out.",
    "Kebabs: same-size pieces cook evenly.",
    "Peri-peri chicken: marinate the night before.",
    "Spatchcock a chicken so it cooks faster and evenly.",
    "Pork chops: braai until just done so they stay juicy.",
    "Use a meat thermometer: 57°C for medium-rare beef.",
    "Chicken is done at 75°C in the thickest part.",
    "Hand test: 2 seconds = hot, 5 seconds = medium.",
    "Too hot? Raise the grid instead of waiting.",
    "Too cool? Push the coals closer together.",
    "Flames mean fat is dripping: move the meat over.",
    "A hinged grid makes turning wors and chops easy.",
    "Keep salads cold in the shade, away from the fire.",
    "Start with a clean braai: old ash blocks airflow.",
    "Open the vents on a kettle braai for more heat.",
    "Close the vents halfway to slow the fire down.",
    "Light coals in a pyramid for better airflow.",
    "Firelighters under the coals, not on top.",
    "Never use petrol to start a fire.",
    "Let the firelighter smell burn off before cooking.",
    "Briquettes burn longer: great for big crowds.",
    "Mix charcoal and briquettes: fast start, long burn.",
    "Top up with fresh coals at the edge, not the middle.",
    "Leftover briquettes? Close the lid to snuff them out.",
    "Store your fuel off the ground in a dry spot.",
    "Wind blowing? Shield the braai so it burns evenly.",
    "Rainy day? Keep a covered spot for your braai.",
    "Braai early on hot days and avoid the midday sun.",
    "Keep water and a bucket of sand close by.",
    "Never braai indoors or in a closed garage.",
    "Kids around? Make a safe zone around the braai.",
    "Let ash cool completely before you throw it out.",
    "Marinade with sugar burns fast: baste at the end.",
    "Dry rub tonight, braai tomorrow: more flavour.",
    "Salt, pepper and good coals: often all you need.",
    "Rosemary sprigs make a great basting brush.",
    "Lemon on fish right before it comes off the fire.",
    "Rest chicken 5 minutes before you carve it.",
    "Slice wors on an angle for a better look.",
    "Warm the plates near the fire before you serve.",
    "Pap tastes better with a tomato and onion sauce.",
    "Make the sauce while the coals heat up.",
    "Prep everything before the fire is ready.",
    "One person, one pair of tongs: the braai master rules.",
    "Big braai? Light a second fire for the sides.",
    "Cook vegetables first, meat when coals are hottest.",
    "Wipe the grid with half an onion to clean it.",
    "Cast iron pots love steady briquette heat.",
    "Potjie: layer meat first, vegetables on top, don't stir.",
    "Keep the lid on your potjie and be patient.",
    "Bread in a pot: braai bread on low coals.",
    "Roosterkoek: turn often over gentle coals.",
    "Sweet corn fritters fry nicely on a braai skottel.",
    "Eggs and bacon on a skottel: braai breakfast!",
    "A braai pan lets you cook sauces on the coals.",
]

SEASON_LINES = {
    "festive": ["🎄 Festive season braai in Mzansi", "🎉 Holiday braai season", "🎆 Festive fires and good food",
                "🎄 Happy holidays from our fire to yours", "✨ Festive season, lekker coals",
                "🎉 Holidays are for braaiing", "🎄 Season's greetings, braai lovers", "🎆 Celebrate around the fire",
                "☀️ Summer holidays, festive braais"],
    "summer": ["☀️ Summer braai season in Mzansi", "☀️ Long summer days, longer braais", "🌅 Summer sunsets and glowing coals",
               "☀️ Hot summer, hotter coals", "🏖️ Summer holidays, braai days", "☀️ Mzansi summer: fire up!",
               "🌞 Summer evenings around the fire", "☀️ Braai weather all summer long"],
    "autumn": ["🍂 Autumn evenings by the fire", "🍂 Cool autumn nights, warm coals", "🍁 Autumn braai season",
               "🍂 Crisp air, glowing coals", "🍁 Autumn: perfect braai weather", "🍂 Golden autumn braai days"],
    "winter": ["❄️ Winter warmer: braai all year round", "❄️ Cold nights, hot coals", "🔥 Winter braai, warm hearts",
               "❄️ Beat the cold around the fire", "🔥 Winter fires and good food", "❄️ Braai all winter long"],
    "spring": ["🌸 Spring braai season is back", "🌼 Spring is here: fire up!", "🌸 Warm spring evenings by the fire",
               "🌷 Spring days, braai days", "🌸 Hello spring, hello braai", "🌼 Fresh spring, fresh coals"],
}


def history(exclude_date: str = ""):
    """Everything posted before, oldest first: list of dicts with caption/headlines/subs/tips."""
    out = []
    if not POSTS.exists():
        return out
    for f in sorted(POSTS.glob("*/post.json")):
        if f.parent.name == exclude_date:
            continue
        try:
            p = json.loads(f.read_text())
        except Exception:  # noqa: BLE001
            continue
        slides = p.get("reel", {}).get("slides", [])
        out.append({
            "date": p.get("date", f.parent.name),
            "caption": p.get("caption", "").split("\n\n")[0].strip(),
            "season_line": (p.get("caption", "").split("\n\n") + ["", ""])[1].strip(),
            "headlines": {p.get("feed", {}).get("headline", "")} | {s.get("headline", "") for s in slides[:1]},
            "subs": {p.get("feed", {}).get("sub", "")} | {s.get("sub", "") for s in slides[:1]},
            "tips": {s.get("headline", "") for s in slides[1:2]},
        })
    return out


class Picker:
    """Chooses text that was never posted before."""

    def __init__(self, hist, rng):
        self.rng = rng
        self.captions = {h["caption"] for h in hist}
        self.headlines = set().union(*(h["headlines"] for h in hist)) if hist else set()
        self.subs = set().union(*(h["subs"] for h in hist)) if hist else set()
        self.tips = set().union(*(h["tips"] for h in hist)) if hist else set()
        recent = hist[-15:]
        self.recent_text = " ".join(h["caption"] for h in recent)
        self.recent_season = [h["season_line"] for h in hist[-6:]]
        self.order = [h for h in hist]

    def _first_new(self, options, used):
        for o in options:
            if o and o not in used:
                return o
        return None

    def _least_recent(self, options, field):
        """All used already: take the one posted longest ago."""
        last = {}
        for i, h in enumerate(self.order):
            vals = h[field] if isinstance(h[field], set) else {h[field]}
            for o in options:
                if o in vals:
                    last[o] = i
        return min(options, key=lambda o: last.get(o, -1))

    def caption(self, theme_captions, context, fill):
        for c in theme_captions:
            if fill(c) not in self.captions:
                return fill(c)
        openers = OPENERS.get(context, OPENERS["default"])
        combos = [(o, m, q) for o in openers for m in MIDDLES for q in QUESTIONS]
        self.rng.shuffle(combos)
        # Best: no part seen in the last 15 posts. Then: just never posted as a whole.
        for strict in (True, False):
            for o, m, q in combos:
                text = f"{o} {m} {q}"
                if text in self.captions:
                    continue
                if strict and (o in self.recent_text or m in self.recent_text or q in self.recent_text):
                    continue
                return text
        return f"{combos[0][0]} {combos[0][1]} {combos[0][2]}"

    def headline(self, theme_headlines):
        h = self._first_new(theme_headlines, self.headlines)
        if h:
            return h
        combos = [f"{a} {b}" for a in HEAD_A for b in HEAD_B]
        self.rng.shuffle(combos)
        return self._first_new(combos, self.headlines) or self._least_recent(combos, "headlines")

    def sub(self, theme_subs, avoid=()):
        used = self.subs | set(avoid)
        pool = list(SUBS)
        self.rng.shuffle(pool)
        return (self._first_new(theme_subs, used) or self._first_new(pool, used)
                or self._least_recent([s for s in SUBS if s not in avoid], "subs"))

    def tip(self, theme_tips, fill):
        filled = [fill(t) for t in theme_tips]
        pool = list(TIPS)
        self.rng.shuffle(pool)
        extra = [m for m in MIDDLES if m not in self.recent_text]  # braai lines not in a recent caption
        self.rng.shuffle(extra)
        return (self._first_new(filled, self.tips) or self._first_new(pool, self.tips)
                or self._first_new(extra, self.tips) or self._least_recent(TIPS, "tips"))

    def season_line(self, season):
        lines = list(SEASON_LINES[season])
        self.rng.shuffle(lines)
        return self._first_new(lines, set(self.recent_season)) or lines[0]
