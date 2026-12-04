#!/usr/bin/env python3
"""
Generate programmatic static SEO landing pages, sitemap.xml, and robots.txt for Kids.tube.

Generates 1,025+ SEO pages:
- 2 age pages:             age-2-5/index.html, age-6-10/index.html
- 7 topic pages:           topics/<slug>/index.html
- 30 channel pages:        channels/<slug>/index.html
- 600 video blog pages:    videos/<slug>/index.html
- 15 root keyword pages:   <keyword-slug>/index.html
- 41 age/grade guides:     guides/<slug>/index.html
- 330 channel+facet guides: guides/<channel-slug>-<facet-slug>/index.html
- sitemap.xml              (1,026 canonical URLs under https://kids-tube-apk.pages.dev/)
- robots.txt
"""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CHANNELS_PATH = ROOT_DIR / "data" / "channels.json"
ALLOWLIST_PATH = ROOT_DIR / "data" / "allowlist.json"
CANONICAL_ORIGIN = "https://kids-tube-apk.pages.dev"

TOPICS: list[dict[str, Any]] = [
    {
        "slug": "numbers",
        "name": "Numbers",
        "emoji": "🔢",
        "headline": "Numbers & Counting Videos for Kids",
        "topic_phrase": "counting, numbers, and early math patterns",
        "meta_desc": (
            "Explore safe, ad-free counting, addition, multiplication, and early math videos "
            "for kids from Numberblocks, Khan Academy Kids, and trusted educators on Kids.tube."
        ),
        "intro": (
            "Build joyful number sense with animated counting adventures, skip-counting songs, "
            "and hands-on math puzzles. Curated from Numberblocks, Khan Academy Kids, and "
            "Scratch Garden with zero ads, zero Shorts, and no autoplay."
        ),
        "channels": {"Numberblocks"},
        "older_categories": set(),
        "og_categories": set(),
        "keywords": re.compile(
            r"\b(numbers?|count(?:ing)?|math|addition|subtract(?:ion)?|multiply|multiplication|fraction|shapes?|geometry|123s?)\b",
            re.I,
        ),
    },
    {
        "slug": "letters",
        "name": "Letters",
        "emoji": "🔤",
        "headline": "Letters, Phonics & Early Reading Videos",
        "topic_phrase": "phonics, letter sounds, and early literacy",
        "meta_desc": (
            "Watch parent-approved ABC, phonics, letter sounds, and speech-building videos "
            "from Alphablocks, Ms Rachel, and Sesame Street on Kids.tube."
        ),
        "intro": (
            "Support early literacy with clear phonics blending, alphabet songs, and gentle "
            "vocabulary lessons. Hand-picked from Alphablocks, Ms Rachel, Sesame Street, and "
            "Khan Academy Kids in a distraction-free, no-comment player."
        ),
        "channels": {"Alphablocks"},
        "older_categories": set(),
        "og_categories": set(),
        "keywords": re.compile(
            r"\b(letters?|abc(?:s)?|alphabet|phonics|reading|read-?along|vowels?|spell(?:ing)?|words?|rhym(?:e|ing)|speech)\b",
            re.I,
        ),
    },
    {
        "slug": "science",
        "name": "Science",
        "emoji": "🔬",
        "headline": "Science, Space & STEM Experiment Videos",
        "topic_phrase": "science experiments, space, and how the world works",
        "meta_desc": (
            "Discover curious, age-appropriate science, space, engineering, and human biology "
            "videos from SciShow Kids, NASA Space Place, Mark Rober, and Mystery Doug."
        ),
        "intro": (
            "Spark everyday curiosity with kid-friendly chemistry experiments, planetary tours, "
            "and engineering builds from SciShow Kids, NASA Space Place, Science Max, "
            "Crash Course Kids, Operation Ouch, and Mark Rober."
        ),
        "channels": {
            "SciShow Kids",
            "Crash Course Kids",
            "Mystery Doug",
            "Science Max",
            "NASA Space Place",
            "Operation Ouch",
            "Mark Rober",
            "MinuteEarth",
            "Peekaboo Kidz",
        },
        "older_categories": {"Science"},
        "og_categories": set(),
        "keywords": re.compile(
            r"\b(science|space|planet|earth|experiment|biology|physics|chemistry|engineer(?:ing)?|rocket|solar|volcano|weather)\b",
            re.I,
        ),
    },
    {
        "slug": "stories",
        "name": "Stories",
        "emoji": "📚",
        "headline": "Read-Aloud Books & Storytime Videos",
        "topic_phrase": "illustrated stories, empathy, and read-aloud books",
        "meta_desc": (
            "Cozy up with calm read-aloud picture books and heartwarming family stories "
            "from Storyline Online, Vooks, Bluey Official, Daniel Tiger, and PBS Kids."
        ),
        "intro": (
            "Slow down screen time with illustrated read-aloud storybooks and social-emotional "
            "tales about kindness, imagination, and friendship from Storyline Online, Vooks, "
            "Bluey Official, Daniel Tiger, and PBS Kids."
        ),
        "channels": {"Storyline Online", "Vooks", "Bluey Official", "Daniel Tiger", "PBS Kids"},
        "older_categories": {"Stories"},
        "og_categories": set(),
        "keywords": re.compile(
            r"\b(stor(?:y|ies)|book|read(?:\s+aloud)?|tale|adventure|fable|reading)\b",
            re.I,
        ),
    },
    {
        "slug": "drawing",
        "name": "Drawing",
        "emoji": "🎨",
        "headline": "Kids Drawing, Art & Craft Tutorial Videos",
        "topic_phrase": "step-by-step drawing, painting, and creative crafts",
        "meta_desc": (
            "Follow easy step-by-step drawing lessons and creative crafts for kids from "
            "Art for Kids Hub and Super Simple Play in a safe, ad-free space."
        ),
        "intro": (
            "Grab paper and markers for encouraging, family-friendly drawing guides and hands-on "
            "craft projects led by Art for Kids Hub and creative allow-listed makers — with no "
            "autoplay rabbit holes or comment sections."
        ),
        "channels": {"Art for Kids Hub"},
        "older_categories": {"Drawing"},
        "og_categories": set(),
        "keywords": re.compile(
            r"\b(draw(?:ing)?|art|paint(?:ing)?|sketch|craft|origami|how\s+to\s+draw)\b",
            re.I,
        ),
    },
    {
        "slug": "music",
        "name": "Music",
        "emoji": "🎵",
        "headline": "Safe Sing-Along Songs & Kids Music Videos",
        "topic_phrase": "sing-along nursery rhymes, rhythm, and movement music",
        "meta_desc": (
            "Sing and move along with gentle nursery rhymes, rhythm songs, and educational "
            "tunes from Super Simple Songs, Scratch Garden, and Ms Rachel on Kids.tube."
        ),
        "intro": (
            "Enjoy calm, joyful sing-alongs, movement songs, and catchy learning melodies from "
            "Super Simple Songs, Scratch Garden, and Ms Rachel without overstimulating ads or "
            "unwanted recommendations."
        ),
        "channels": {"Super Simple Songs", "Scratch Garden"},
        "older_categories": {"Music"},
        "og_categories": {"Music"},
        "keywords": re.compile(
            r"\b(songs?|music|sing(?:-?along)?|nursery\s+rhyme|melody|lullaby|dance)\b",
            re.I,
        ),
    },
    {
        "slug": "animals",
        "name": "Animals",
        "emoji": "🦁",
        "headline": "Wildlife, Dinosaurs & Animal Videos for Kids",
        "topic_phrase": "wildlife, dinosaurs, pets, and natural habitats",
        "meta_desc": (
            "Meet ocean creatures, dinosaurs, pets, and wild habitats with safe English animal "
            "videos from National Geographic Kids, MinuteEarth, and SciShow Kids."
        ),
        "intro": (
            "Explore the natural world through real wildlife footage and fascinating creature facts "
            "from National Geographic Kids, MinuteEarth, SciShow Kids, and Peekaboo Kidz — "
            "100% allow-listed and Shorts-free."
        ),
        "channels": {"National Geographic Kids"},
        "older_categories": set(),
        "og_categories": set(),
        "keywords": re.compile(
            r"\b(animals?|wildlife|dinosaurs?|dogs?|cats?|pupp(?:y|ies)|whales?|sharks?|lions?|tigers?|bears?|birds?|oceans?|bugs?|insects?|butterfl(?:y|ies)|frogs?|penguins?|elephants?|fish|zoo|pets?)\b",
            re.I,
        ),
    },
]

TOPIC_BY_SLUG = {t["slug"]: t for t in TOPICS}

ROOT_KEYWORD_PAGES: list[dict[str, Any]] = [
    {
        "slug": "learn-abc",
        "title": "Learn ABC Videos for Kids — Phonics & Alphabet | Kids.tube",
        "h1": "Learn ABC: Safe Alphabet & Phonics Videos",
        "meta_desc": "Help toddlers and preschoolers learn ABC letters and phonics sounds with ad-free videos from Alphablocks, Ms Rachel, and Sesame Street.",
        "intro": "Gentle, parent-approved ABC songs, letter recognition, and early phonics videos curated from Alphablocks, Ms Rachel, and Sesame Street.",
        "age_mode": "2-5",
        "topic_slug": "letters",
        "query": "abc alphabet letter phonics",
        "badge": "Ages 2–5 • Phonics & ABCs",
    },
    {
        "slug": "learn-colors",
        "title": "Learn Colors Videos for Toddlers & Preschoolers | Kids.tube",
        "h1": "Learn Colors with Safe Nursery & Preschool Videos",
        "meta_desc": "Playful, calm color recognition videos and songs for toddlers from Super Simple Songs, Ms Rachel, and Khan Academy Kids.",
        "intro": "Bright, low-stimulation videos that teach primary and rainbow colors through songs, art, and everyday objects with zero ads or Shorts.",
        "age_mode": "2-5",
        "topic_slug": "music",
        "query": "color colors rainbow paint",
        "badge": "Ages 2–5 • Color Recognition",
    },
    {
        "slug": "learn-numbers",
        "title": "Learn Numbers Videos for Kids — Counting & Math | Kids.tube",
        "h1": "Learn Numbers: Counting & Early Math Videos",
        "meta_desc": "Safe counting and number recognition videos for kids featuring Numberblocks, Super Simple Songs, and Scratch Garden on Kids.tube.",
        "intro": "Fun visual counting from 1 to 100, number bonds, and early math confidence with Numberblocks, Ms Rachel, and Scratch Garden.",
        "age_mode": "2-5",
        "topic_slug": "numbers",
        "query": "number numbers count counting math",
        "badge": "Ages 2–5 • Numbers & Counting",
    },
    {
        "slug": "shapes-for-kids",
        "title": "Shapes for Kids — Safe Learning Videos | Kids.tube",
        "h1": "Shapes for Kids: Circles, Squares & Geometry Videos",
        "meta_desc": "Teach circles, triangles, squares, and 3D shapes safely with Numberblocks, Sesame Street, and Khan Academy Kids on Kids.tube.",
        "intro": "Explore 2D and 3D shapes in everyday life through playful stories, songs, and guided drawing with zero ads or autoplay traps.",
        "age_mode": "2-5",
        "topic_slug": "numbers",
        "query": "shape shapes circle square triangle",
        "badge": "Ages 2–5 • Shapes & Patterns",
    },
    {
        "slug": "science-for-kids",
        "title": "Science for Kids — Safe STEM & Space Videos | Kids.tube",
        "h1": "Science for Kids: Curated STEM, Space & Nature Videos",
        "meta_desc": "Watch verified English science experiments, space explainers, and biology videos for kids from SciShow Kids, NASA, and Science Max.",
        "intro": "Real-world science answers, hands-on STEM experiments, and solar system adventures tailored for elementary curiosity.",
        "age_mode": "6-10",
        "topic_slug": "science",
        "query": "science space experiment earth planet",
        "badge": "Ages 6–10 • STEM Discovery",
    },
    {
        "slug": "safe-kids-videos",
        "title": "Safe Kids Videos — 100% Allow-Listed, No Shorts | Kids.tube",
        "h1": "Safe Kids Videos: Curated English Channels Only",
        "meta_desc": "Browse 600 curated 3+ minute safe kids videos across 30 trusted channels on Kids.tube with no Shorts, no ads, and no tracking.",
        "intro": "Every video on Kids.tube comes strictly from 30 vetted English educational and family channels with Shorts, unboxing, and AI slop blocked.",
        "age_mode": "6-10",
        "topic_slug": "",
        "query": "kids safe learning story science",
        "badge": "30 Safe Channels • No Shorts",
    },
    {
        "slug": "best-youtube-channels-for-toddlers",
        "title": "Best YouTube Channels for Toddlers (Safe List) | Kids.tube",
        "h1": "Best Safe Video Channels for Toddlers & Preschoolers",
        "meta_desc": "Parent-recommended toddler channels including Ms Rachel, Bluey Official, Sesame Street, Numberblocks, and Daniel Tiger on Kids.tube.",
        "intro": "A calm, parent-vetted nursery lineup featuring Ms Rachel, Bluey Official, Daniel Tiger, Sesame Street, and Super Simple Songs.",
        "age_mode": "2-5",
        "topic_slug": "stories",
        "query": "bluey sesame daniel rachel songs",
        "badge": "Ages 2–5 • Parent Favorites",
    },
    {
        "slug": "learning-for-children",
        "title": "Learning for Children — Trusted Educational Videos | Kids.tube",
        "h1": "Learning for Children: Safe Educational Video Library",
        "meta_desc": "Structured, ad-free educational videos for children covering reading, math, science, history, and art on Kids.tube.",
        "intro": "Turn screen time into meaningful discovery across phonics, math, earth science, drawing, and read-aloud books.",
        "age_mode": "6-10",
        "topic_slug": "science",
        "query": "learn learning school math science history",
        "badge": "Ages 6–10 • Full Curriculum Mix",
    },
    {
        "slug": "counting-numbers",
        "title": "Counting Numbers Videos for Toddlers & Kids | Kids.tube",
        "h1": "Counting Numbers: Sing-Along & Visual Math Videos",
        "meta_desc": "Practice counting 1 to 20, skip counting, and basic sums with Numberblocks and Super Simple Songs in a safe player.",
        "intro": "Step-by-step counting songs and visual number stories designed to make early math intuitive and fun for young learners.",
        "age_mode": "2-5",
        "topic_slug": "numbers",
        "query": "count counting number numbers ten",
        "badge": "Ages 2–5 • Counting Practice",
    },
    {
        "slug": "alphabet-learning",
        "title": "Alphabet Learning Videos — Safe Reading Prep | Kids.tube",
        "h1": "Alphabet Learning: Letter Sounds & Word Blending",
        "meta_desc": "Master A-to-Z letter sounds and sight words safely with Alphablocks, Khan Academy Kids, and Sesame Street.",
        "intro": "Engaging alphabet stories and phonics blending clips that help young readers connect letters to spoken sounds.",
        "age_mode": "2-5",
        "topic_slug": "letters",
        "query": "alphabet letter letters phonics word",
        "badge": "Ages 2–5 • Reading Readiness",
    },
    {
        "slug": "learn-the-alphabet",
        "title": "Learn the Alphabet — Safe Kids Songs & Clips | Kids.tube",
        "h1": "Learn the Alphabet with Gentle Songs & Stories",
        "meta_desc": "Sing the ABCs and explore every letter of the alphabet with Ms Rachel, Alphablocks, and Super Simple Songs on Kids.tube.",
        "intro": "Calm alphabet songs, letter tracing inspiration, and playful phonics adventures without noisy pop-ups or autoplay.",
        "age_mode": "2-5",
        "topic_slug": "letters",
        "query": "alphabet abc song letter read",
        "badge": "Ages 2–5 • A–Z Songs",
    },
    {
        "slug": "colors-for-toddlers",
        "title": "Colors for Toddlers — Calm Nursery Videos | Kids.tube",
        "h1": "Colors for Toddlers: Gentle Visual Learning Videos",
        "meta_desc": "Low-stimulation videos teaching colors to toddlers safely via Ms Rachel, Super Simple Songs, and Super Simple Play.",
        "intro": "Soothing, slower-paced nursery videos introducing red, blue, yellow, green, and sorting games for ages 2 to 5.",
        "age_mode": "2-5",
        "topic_slug": "music",
        "query": "color colors rainbow red blue",
        "badge": "Ages 2–5 • Toddler Safe",
    },
    {
        "slug": "colors-and-numbers",
        "title": "Colors and Numbers Videos for Preschoolers | Kids.tube",
        "h1": "Colors and Numbers: Preschool Foundations",
        "meta_desc": "Combine color sorting and counting practice with safe preschool videos from Numberblocks, Ms Rachel, and Super Simple Songs.",
        "intro": "Interactive preschool songs and stories blending color matching with counting skills for confident early learners.",
        "age_mode": "2-5",
        "topic_slug": "numbers",
        "query": "color colors number count shapes",
        "badge": "Ages 2–5 • Colors & Counting",
    },
    {
        "slug": "preschool-learning-videos",
        "title": "Preschool Learning Videos (Ages 2–5) | Kids.tube",
        "h1": "Preschool Learning Videos: Speech, Songs & Play",
        "meta_desc": "Curated preschool learning videos for ages 2–5 featuring Ms Rachel, Numberblocks, Alphablocks, Daniel Tiger, and Vooks.",
        "intro": "Support kindergarten readiness with speech modeling, social-emotional stories, counting, and phonics in a picture-first layout.",
        "age_mode": "2-5",
        "topic_slug": "stories",
        "query": "preschool toddler learn song story",
        "badge": "Ages 2–5 • Preschool Prep",
    },
    {
        "slug": "educational-videos-for-kids",
        "title": "Educational Videos for Kids (Ages 6–10) | Kids.tube",
        "h1": "Educational Videos for Kids: Science, History & Art",
        "meta_desc": "Explore 3+ minute educational videos for kids covering science, history, drawing, and storytelling on Kids.tube.",
        "intro": "High-trust English educational channels for elementary learners, featuring Crash Course Kids, Free School, Homeschool Pop, and National Geographic Kids.",
        "age_mode": "6-10",
        "topic_slug": "science",
        "query": "science history math drawing space",
        "badge": "Ages 6–10 • Elementary Learning",
    },
]

AGE_TOPIC_AND_GRADE_GUIDES: list[dict[str, Any]] = [
    # Age 2-5 combos (10)
    ("age-2-5-numbers", "2-5", None, "numbers", "numbers count math", "Ages 2–5 Numbers & Counting Guide", "Gentle counting, Numberblocks adventures, and early number sense for ages 2 to 5."),
    ("age-2-5-letters", "2-5", None, "letters", "letters abc phonics", "Ages 2–5 Letters & ABC Guide", "Playful phonics, letter recognition, and early speech modeling for ages 2 to 5."),
    ("age-2-5-colors", "2-5", None, "music", "colors color rainbow", "Ages 2–5 Colors & Sorting Guide", "Calm color songs, painting play, and sorting activities for toddlers ages 2 to 5."),
    ("age-2-5-shapes", "2-5", None, "numbers", "shapes circle square triangle", "Ages 2–5 Shapes & Patterns Guide", "Visual shape recognition and pattern songs built for preschool attention spans."),
    ("age-2-5-songs", "2-5", None, "music", "song songs rhyme sing", "Ages 2–5 Sing-Along Songs Guide", "Nursery rhymes, action songs, and gentle rhythm music for ages 2 to 5."),
    ("age-2-5-stories", "2-5", None, "stories", "story stories book bluey", "Ages 2–5 Read-Aloud Stories Guide", "Warm, illustrated picture books and social-emotional tales for ages 2 to 5."),
    ("age-2-5-animals", "2-5", None, "animals", "animal animals dog farm zoo", "Ages 2–5 Friendly Animal Videos", "Gentle animal songs, farmyard friends, and playful creature stories for ages 2 to 5."),
    ("age-2-5-phonics", "2-5", None, "letters", "phonics sound vowel word", "Ages 2–5 Phonics & Speech Guide", "Clear letter sounds and word blending with Alphablocks and Ms Rachel."),
    ("age-2-5-reading", "2-5", None, "stories", "read reading book vooks", "Ages 2–5 Early Reading & Books", "Animated read-alongs from Vooks, Storyline Online, and Khan Academy Kids."),
    ("age-2-5-bedtime", "2-5", None, "stories", "sleep bedtime lullaby calm", "Ages 2–5 Calm & Bedtime Videos", "Slower-paced lullabies, yoga stories, and cozy bedtime books for winding down."),
    # Age 6-10 combos (12)
    ("age-6-10-science", "6-10", None, "science", "science experiment stem", "Ages 6–10 Science & Experiments", "Curious STEM explanations and hands-on experiments for elementary kids."),
    ("age-6-10-stories", "6-10", None, "stories", "story stories book adventure", "Ages 6–10 Stories & Read-Alouds", "Engaging illustrated chapter read-alouds and narrative episodes for ages 6 to 10."),
    ("age-6-10-drawing", "6-10", None, "drawing", "draw drawing art sketch", "Ages 6–10 Drawing & Art Lessons", "Step-by-step drawing tutorials and creative projects from Art for Kids Hub."),
    ("age-6-10-history", "6-10", None, "stories", "history world biography", "Ages 6–10 History & World Culture", "Kid-friendly biographies, civilizations, and historical explainers from Free School & Homeschool Pop."),
    ("age-6-10-music", "6-10", None, "music", "music song rhythm grammar", "Ages 6–10 Educational Music & Rhythm", "Catchy educational songs covering math, grammar, and creative movement."),
    ("age-6-10-animals", "6-10", None, "animals", "animals wildlife ocean dinosaur", "Ages 6–10 Wildlife & Animals", "Real animal documentaries and earth biology for ages 6 to 10."),
    ("age-6-10-space", "6-10", None, "science", "space planet solar rocket mars", "Ages 6–10 Space & Astronomy", "Explore planets, stars, and NASA missions for elementary space fans."),
    ("age-6-10-math", "6-10", None, "numbers", "math multiply fraction number", "Ages 6–10 Elementary Math & Logic", "Multiplication, fractions, and visual math problem-solving for ages 6 to 10."),
    ("age-6-10-experiments", "6-10", None, "science", "experiment build science max", "Ages 6–10 Hands-On Experiments", "Big science builds, kitchen chemistry, and engineering challenges."),
    ("age-6-10-reading", "6-10", None, "stories", "book reading story vocabulary", "Ages 6–10 Reading & Literature", "Inspiring read-aloud stories and comprehension builders for growing readers."),
    ("age-6-10-geography", "6-10", None, "science", "earth geography map world", "Ages 6–10 Geography & Earth Facts", "Explore continents, landforms, and world cultures safely."),
    ("age-6-10-biology", "6-10", None, "science", "body biology bone brain nature", "Ages 6–10 Human Body & Biology", "How bones, muscles, and ecosystems work with Operation Ouch & SciShow Kids."),
    # Exact ages 2..10 (9)
    ("age-2", "2-5", 2, "music", "toddler baby song first words", "Safe Videos for 2-Year-Olds", "Calm, speech-rich nursery clips and gentle songs curated specifically for 2-year-olds."),
    ("age-3", "2-5", 3, "letters", "preschool abc colors counting", "Safe Videos for 3-Year-Olds", "Engaging 3+ minute stories, colors, counting, and empathy shows for 3-year-olds."),
    ("age-4", "2-5", 4, "numbers", "phonics numberblocks bluey", "Safe Videos for 4-Year-Olds", "Pre-K phonics, Numberblocks math, and imaginative play episodes for 4-year-olds."),
    ("age-5", "2-5", 5, "stories", "kindergarten reading math yoga", "Safe Videos for 5-Year-Olds", "Kindergarten-ready reading stories, early sums, and movement for 5-year-olds."),
    ("age-6", "6-10", 6, "science", "science drawing stories animals", "Safe Videos for 6-Year-Olds", "First-grade curiosity across science, step-by-step drawing, and animal facts for 6-year-olds."),
    ("age-7", "6-10", 7, "science", "space wildlife drawing history", "Safe Videos for 7-Year-Olds", "Hands-on STEM questions, wildlife wonders, and creative drawing for 7-year-olds."),
    ("age-8", "6-10", 8, "science", "engineering earth science animals", "Safe Videos for 8-Year-Olds", "Unlocks age 8+ favorites like Mark Rober and MinuteEarth alongside core elementary channels."),
    ("age-9", "6-10", 9, "science", "experiment engineering history", "Safe Videos for 9-Year-Olds", "Deeper STEM experiments, human biology, and world history for 9-year-olds."),
    ("age-10", "6-10", 10, "science", "science history engineering space", "Safe Videos for 10-Year-Olds", "Upper-elementary STEM builds, earth science, and curated discovery for 10-year-olds."),
    # Grade & parent guides (10)
    ("toddler-songs", "2-5", None, "music", "toddler song rhyme lullaby", "Safe Toddler Songs & Nursery Rhymes", "Gentle sing-along nursery rhymes with zero ads or jarring transitions."),
    ("preschool-phonics", "2-5", None, "letters", "phonics letter abc sound", "Preschool Phonics & Letter Sounds", "Step-by-step phonics blending and alphabet songs for preschool learners."),
    ("kindergarten-math", "2-5", None, "numbers", "count addition shapes number", "Kindergarten Math & Counting Videos", "Visual addition, shapes, and counting up to 100 for kindergarteners."),
    ("first-grade-reading", "6-10", None, "stories", "story book read reading", "First Grade Read-Aloud & Story Videos", "Illustrated books and story comprehension clips for first-grade readers."),
    ("second-grade-science", "6-10", None, "science", "science earth animal weather", "Second Grade Science Discovery Videos", "Weather, habitats, magnets, and curiosity-driven second-grade science."),
    ("third-grade-history", "6-10", None, "stories", "history world biography", "Third Grade History & Biography Videos", "Accessible historical biographies and geography lessons for third graders."),
    ("stem-for-kids", "6-10", None, "science", "stem science engineering math", "STEM for Kids: Science, Tech & Engineering", "Creative builds, physics puzzles, and space science from Mark Rober, NASA, and Science Max."),
    ("homeschool-videos", "6-10", None, "science", "homeschool history science math", "Homeschool Safe Video Curriculum", "Curated English video supplements for homeschooling families across K–5 subjects."),
    ("bedtime-stories-for-kids", "2-5", None, "stories", "story book calm bedtime", "Calm Bedtime Stories for Kids", "Soothing read-aloud picture books and gentle mindfulness before sleep."),
    ("no-shorts-kids-videos", "6-10", None, "science", "safe learning science stories", "No-Shorts Kids Videos (3+ Minutes Only)", "Every single video on Kids.tube is 3+ minutes long, blocking rapid-fire Shorts loops."),
]

# Channel-specific facets respecting strict age suitability.
# Nursery-only (2-5): Ms Rachel, Daniel Tiger, Super Simple Play with Caitie
# Dual-age (2-5 & 6-10): 13 channels
# Older 6-10 (minAge 6): 11 channels
# Age 8-10+ (minAge 8): Mark Rober, MinuteEarth
# Age 10+ (minAge 10): TED-Ed

CHANNEL_FACET_MAP: dict[str, list[tuple[str, str, str, str]]] = {
    # (facet_slug, facet_label, topic_slug, keyword_query)
    "Ms Rachel": [
        ("numbers", "Numbers & Counting", "numbers", "number count"),
        ("letters", "Letters & ABCs", "letters", "letter abc phonics"),
        ("songs", "Songs & Rhymes", "music", "song music rhyme"),
        ("first-words", "First Words & Speech", "letters", "words speech talk"),
        ("toddlers", "Toddler Learning", "letters", "toddler baby learn"),
        ("baby-learning", "Baby Language Play", "letters", "baby talk speech"),
        ("phonics", "Phonics & Sounds", "letters", "phonics sound letter"),
        ("colors", "Colors & Sorting", "music", "color colors rainbow"),
        ("shapes", "Shapes & Matching", "numbers", "shape shapes"),
        ("preschool", "Preschool Prep", "stories", "preschool learn"),
        ("safe-videos", "Safe 3+ Min Videos", "letters", "rachel learn song"),
    ],
    "Sesame Street": [
        ("abc", "ABCs & Letters", "letters", "abc alphabet letter"),
        ("numbers", "Numbers & Counting", "numbers", "number count"),
        ("kindness", "Kindness & Feelings", "stories", "kind friend share"),
        ("songs", "Sing-Along Songs", "music", "song music sing"),
        ("stories", "Storytime & Episodes", "stories", "story episode"),
        ("toddlers", "Toddler Favorites", "stories", "elmo toddler"),
        ("preschool", "Preschool Learning", "letters", "preschool learn"),
        ("animals", "Animal Friends", "animals", "animal dog bird"),
        ("science", "Everyday Curiosity", "science", "science space"),
        ("colors", "Colors & Shapes", "music", "color shape"),
        ("safe-videos", "Safe Sesame Clips", "stories", "sesame street"),
    ],
    "Numberblocks": [
        ("counting", "Counting 1 to 100", "numbers", "count counting"),
        ("addition", "Addition & Sums", "numbers", "add addition plus"),
        ("multiplication", "Times Tables & Multiply", "numbers", "multiply times"),
        ("shapes", "Shapes & Patterns", "numbers", "shape square circle"),
        ("preschool", "Preschool Math", "numbers", "preschool one two"),
        ("kindergarten", "Kindergarten Numbers", "numbers", "ten twenty"),
        ("elementary", "Elementary Math", "numbers", "math number"),
        ("math-songs", "Number Songs", "music", "song sing"),
        ("ages-2-5", "Ages 2–5 Nursery Math", "numbers", "count number"),
        ("ages-6-10", "Ages 6–10 Math Puzzles", "numbers", "multiply fraction"),
        ("safe-videos", "Safe Numberblocks Clips", "numbers", "numberblocks"),
    ],
    "Alphablocks": [
        ("phonics", "Phonics & Blending", "letters", "phonics sound blend"),
        ("abc", "ABC Alphabet", "letters", "abc alphabet"),
        ("vowels", "Vowels & Digraphs", "letters", "vowel letter"),
        ("reading", "Early Reading", "letters", "read reading word"),
        ("spelling", "Word Building & Spelling", "letters", "spell word"),
        ("preschool", "Preschool Letters", "letters", "letter sound"),
        ("kindergarten", "Kindergarten Phonics", "letters", "word read"),
        ("rhymes", "Rhyming Words", "letters", "rhyme song"),
        ("ages-2-5", "Ages 2–5 Letter Fun", "letters", "abc letter"),
        ("ages-6-10", "Ages 6–10 Reading Fluency", "letters", "read spell"),
        ("safe-videos", "Safe Alphablocks Clips", "letters", "alphablocks"),
    ],
    "Super Simple Songs": [
        ("nursery-rhymes", "Classic Nursery Rhymes", "music", "rhyme song"),
        ("counting-songs", "Counting Songs", "numbers", "count number"),
        ("abc-songs", "ABC & Phonics Songs", "letters", "abc alphabet"),
        ("animal-songs", "Animal Songs", "animals", "animal shark duck"),
        ("colors", "Color Songs", "music", "color rainbow"),
        ("bedtime", "Bedtime & Lullabies", "music", "sleep lullaby"),
        ("toddlers", "Toddler Dance & Play", "music", "dance clap"),
        ("preschool", "Preschool Circle Time", "music", "preschool"),
        ("seasons", "Seasons & Holidays", "music", "christmas halloween"),
        ("shapes", "Shape Songs", "numbers", "shape circle"),
        ("safe-videos", "Safe Sing-Alongs", "music", "super simple"),
    ],
    "PBS Kids": [
        ("shows", "Animated Shows", "stories", "episode show"),
        ("science", "Early Science & Nature", "science", "science nature"),
        ("stories", "Character Stories", "stories", "story friend"),
        ("kindness", "Social-Emotional Skills", "stories", "kind share feel"),
        ("preschool", "Preschool Shows", "stories", "preschool"),
        ("elementary", "Elementary Discovery", "science", "explore learn"),
        ("reading", "Reading & Literacy", "letters", "read word"),
        ("math", "Everyday Math", "numbers", "count math"),
        ("animals", "Nature & Wildlife", "animals", "animal wild"),
        ("songs", "Show Songs", "music", "song music"),
        ("safe-videos", "Safe PBS Kids Videos", "stories", "pbs kids"),
    ],
    "Khan Academy Kids": [
        ("reading", "Read-Alongs & Books", "stories", "read book story"),
        ("counting", "Counting & Math", "numbers", "count math number"),
        ("phonics", "Phonics & Letters", "letters", "letter phonics abc"),
        ("mindfulness", "Calm & Mindfulness", "stories", "calm breathe yoga"),
        ("animals", "Animal Adventures", "animals", "animal kodi"),
        ("preschool", "Preschool Readiness", "letters", "preschool"),
        ("kindergarten", "Kindergarten Prep", "numbers", "kindergarten"),
        ("songs", "Learning Songs", "music", "song music"),
        ("shapes", "Shapes & Logic", "numbers", "shape pattern"),
        ("circle-time", "Circle Time Lessons", "stories", "circle time"),
        ("safe-videos", "Safe Khan Kids Videos", "stories", "khan"),
    ],
    "Storyline Online": [
        ("read-alouds", "Celebrity Read-Alouds", "stories", "read story book"),
        ("picture-books", "Illustrated Picture Books", "stories", "book picture"),
        ("bedtime", "Bedtime Storytime", "stories", "story night"),
        ("kindness", "Kindness & Empathy Books", "stories", "kind friend"),
        ("animals", "Animal Storybooks", "animals", "animal dog bear"),
        ("preschool", "Preschool Storytime", "stories", "story"),
        ("elementary", "Elementary Books", "stories", "book"),
        ("vocabulary", "Vocabulary & Listening", "letters", "word read"),
        ("imagination", "Creative Tales", "stories", "magic dream"),
        ("classroom", "Classroom Favorites", "stories", "storyline"),
        ("safe-videos", "Safe Storyline Books", "stories", "storyline"),
    ],
    "Bluey Official": [
        ("episodes", "Bluey Full Clips", "stories", "bluey bingo"),
        ("family-play", "Imaginative Family Play", "stories", "play game dad mum"),
        ("empathy", "Sharing & Feelings", "stories", "share friend"),
        ("bedtime", "Gentle Bedtime Clips", "stories", "sleep bedtime"),
        ("preschool", "Ages 2–5 Bluey Favorites", "stories", "bluey"),
        ("elementary", "Ages 6–10 Bluey Laughs", "stories", "bluey"),
        ("animals", "Heeler Pup Adventures", "animals", "dog pup"),
        ("holidays", "Holiday & Festive Episodes", "stories", "christmas santa"),
        ("music", "Bluey Songs & Dancing", "music", "dance music"),
        ("sisters", "Bluey & Bingo Games", "stories", "bingo"),
        ("safe-videos", "Safe Bluey Videos", "stories", "bluey"),
    ],
    "Daniel Tiger": [
        ("feelings", "Big Feelings & Emotions", "stories", "feel mad sad happy"),
        ("sharing", "Sharing & Friendship", "stories", "share friend"),
        ("routines", "Daily Routines & Potty", "stories", "sleep brush routine"),
        ("bedtime", "Calm Bedtime Clips", "stories", "bedtime sleep"),
        ("songs", "Strategy Songs", "music", "song sing"),
        ("preschool", "Preschool Social Skills", "stories", "school friend"),
        ("toddlers", "Toddler Kindness", "stories", "daniel tiger"),
        ("family", "Family & Baby Margaret", "stories", "family mom dad"),
        ("kindness", "Helping Neighbors", "stories", "neighbor help"),
        ("stories", "Neighborhood Stories", "stories", "story"),
        ("safe-videos", "Safe Daniel Tiger Clips", "stories", "daniel"),
    ],
    "Art for Kids Hub": [
        ("drawing", "Step-by-Step Drawing", "drawing", "draw how to"),
        ("animals", "Draw Cute Animals", "animals", "dog cat dinosaur"),
        ("cartoons", "Draw Cartoon Characters", "drawing", "cartoon character"),
        ("seasonal-art", "Holiday & Seasonal Art", "drawing", "christmas halloween"),
        ("step-by-step", "Beginner Drawing Guides", "drawing", "easy draw"),
        ("family-crafts", "Family Art Time", "drawing", "art kids"),
        ("preschool-art", "Easy Shapes & Doodles", "drawing", "simple draw"),
        ("elementary-art", "Detailed Sketching", "drawing", "draw realistic"),
        ("vehicles", "Draw Cars, Rockets & Planes", "drawing", "car rocket plane"),
        ("dinosaurs", "Draw Dinosaurs & Dragons", "animals", "dinosaur dragon"),
        ("safe-videos", "Safe Art Lessons", "drawing", "art for kids"),
    ],
    "Cosmic Kids Yoga": [
        ("mindfulness", "Mindfulness & Calm", "stories", "calm zen peace"),
        ("yoga-stories", "Yoga Story Adventures", "stories", "yoga adventure"),
        ("bedtime", "Bedtime Relaxation", "stories", "sleep relax"),
        ("movement", "Active Indoor Movement", "music", "move stretch"),
        ("preschool", "Preschool Yoga", "stories", "yoga"),
        ("elementary", "Elementary Balance", "stories", "cosmic kids"),
        ("animals", "Animal Yoga Poses", "animals", "animal dino unicorn"),
        ("emotions", "Focus & Self-Regulation", "stories", "focus calm"),
        ("stories", "Interactive Tales", "stories", "story"),
        ("brain-breaks", "5-Minute Brain Breaks", "music", "yoga"),
        ("safe-videos", "Safe Cosmic Kids Yoga", "stories", "cosmic"),
    ],
    "Super Simple Play with Caitie": [
        ("crafts", "Simple Kids Crafts", "drawing", "craft make"),
        ("songs", "Songs & Circle Time", "music", "song sing"),
        ("toddlers", "Toddler Playtime", "stories", "play caitie"),
        ("preschool", "Preschool Activities", "stories", "preschool"),
        ("colors", "Colors & Shapes Play", "music", "color shape"),
        ("animals", "Animal Pretend Play", "animals", "animal"),
        ("pretend-play", "Imagination & Dress-Up", "stories", "pretend"),
        ("stories", "Storytime with Caitie", "stories", "story book"),
        ("learning", "Early Learning Games", "letters", "learn"),
        ("seasons", "Seasonal Fun & Holidays", "stories", "winter summer"),
        ("safe-videos", "Safe Caitie Videos", "stories", "caitie"),
    ],
    "Handyman Hal": [
        ("trucks", "Trucks & Heavy Equipment", "science", "truck excavator"),
        ("community-helpers", "Community Helpers", "science", "fire police"),
        ("machines", "How Machines Work", "science", "machine engine"),
        ("trains", "Trains & Vehicles", "science", "train car bus"),
        ("science", "Real-World STEM Tours", "science", "science work"),
        ("preschool", "Preschool Vehicle Fun", "science", "hal"),
        ("elementary", "Elementary Engineering", "science", "build"),
        ("outdoors", "Outdoor Adventures", "animals", "farm zoo"),
        ("tools", "Tools & Workshops", "science", "tool fix"),
        ("explorers", "Field Trip Videos", "science", "tour"),
        ("safe-videos", "Safe Handyman Hal Clips", "science", "handyman"),
    ],
    "Vooks": [
        ("read-alouds", "Animated Read-Alouds", "stories", "book story read"),
        ("bedtime", "Calm Bedtime Books", "stories", "sleep night"),
        ("kindness", "Kindness & Feelings", "stories", "kind friend"),
        ("animals", "Animal Picture Books", "animals", "animal bear dog"),
        ("preschool", "Preschool Storybooks", "stories", "story"),
        ("elementary", "Elementary Read-Alongs", "stories", "book"),
        ("reading", "Reading Comprehension", "letters", "read word"),
        ("seasons", "Seasonal Stories", "stories", "winter fall"),
        ("imagination", "Imaginative Tales", "stories", "magic"),
        ("alphabet", "Word & Letter Books", "letters", "letter word"),
        ("safe-videos", "Safe Vooks Stories", "stories", "vooks"),
    ],
    "Scratch Garden": [
        ("songs", "Catchy Learning Songs", "music", "song sing"),
        ("math", "Math & Counting Songs", "numbers", "count number math"),
        ("grammar", "Grammar & Reading Songs", "letters", "word grammar"),
        ("movement", "Dance & Freeze Games", "music", "dance freeze"),
        ("science", "Fun Science Tunes", "science", "science planet"),
        ("colors", "Color & Pattern Songs", "music", "color pattern"),
        ("preschool", "Preschool Beats", "music", "scratch"),
        ("elementary", "Elementary Brain Breaks", "music", "garden"),
        ("animals", "Silly Animal Songs", "animals", "animal"),
        ("jokes", "Playful Wordplay", "letters", "word"),
        ("safe-videos", "Safe Scratch Garden Clips", "music", "scratch"),
    ],
    "Peekaboo Kidz": [
        ("dr-binocs", "The Dr. Binocs Show", "science", "binocs"),
        ("science", "Everyday Science Answers", "science", "science how why"),
        ("space", "Space & Planets", "science", "space planet earth"),
        ("animals", "Amazing Animal Facts", "animals", "animal dinosaur"),
        ("history", "History & Inventions", "stories", "history invent"),
        ("human-body", "Human Body Explainers", "science", "body brain heart"),
        ("nature", "Weather & Earth Science", "science", "weather volcano"),
        ("preschool", "Curious Young Learners", "science", "learn"),
        ("elementary", "Elementary Science Q&A", "science", "why"),
        ("myth-busters", "Fun Facts & Mysteries", "science", "fact"),
        ("safe-videos", "Safe Peekaboo Kidz Clips", "science", "peekaboo"),
    ],
    "Smile and Learn English": [
        ("animals", "Animals & Habitats", "animals", "animal"),
        ("vocabulary", "English Vocabulary", "letters", "word english"),
        ("math", "Elementary Math", "numbers", "number math"),
        ("geography", "Geography & Countries", "science", "earth map"),
        ("history", "History for Kids", "stories", "history"),
        ("science", "Science & Solar System", "science", "science space"),
        ("human-body", "Body & Health", "science", "body health"),
        ("preschool", "Preschool English", "letters", "learn"),
        ("elementary", "Elementary Lessons", "science", "smile"),
        ("emotions", "Emotions & Values", "stories", "emotion kind"),
        ("safe-videos", "Safe Smile & Learn Clips", "letters", "smile"),
    ],
    # Older 6-10 channels (minAge 6 — NO 2-5/toddler facets)
    "SciShow Kids": [
        ("science", "Science Questions Answered", "science", "science why how"),
        ("animals", "Animal Science", "animals", "animal bug bird"),
        ("space", "Space & Planets", "science", "space moon planet"),
        ("experiments", "Easy Experiments", "science", "experiment"),
        ("weather", "Weather & Earth", "science", "weather volcano"),
        ("human-body", "How Your Body Works", "science", "body brain"),
        ("engineering", "Simple Machines & Builds", "science", "build machine"),
        ("nature", "Plants & Ecosystems", "science", "plant tree"),
        ("dinosaurs", "Dinosaurs & Fossils", "animals", "dinosaur fossil"),
        ("elementary", "Ages 6–10 STEM", "science", "scishow"),
        ("safe-videos", "Safe SciShow Kids Clips", "science", "scishow"),
    ],
    "National Geographic Kids": [
        ("wildlife", "Wild Animals & Habitats", "animals", "animal wild"),
        ("oceans", "Ocean & Sea Creatures", "animals", "ocean shark whale"),
        ("dinosaurs", "Dinosaurs & Prehistory", "animals", "dinosaur"),
        ("science", "Weird But True Science", "science", "science fact"),
        ("geography", "World Geography", "science", "earth world"),
        ("big-cats", "Lions, Tigers & Predators", "animals", "lion tiger cat"),
        ("birds", "Amazing Birds", "animals", "bird eagle penguin"),
        ("conservation", "Protecting Our Planet", "science", "planet nature"),
        ("explorers", "Junior Explorers", "science", "explore"),
        ("elementary", "Ages 6–10 Discovery", "animals", "nat geo"),
        ("safe-videos", "Safe NatGeo Kids Clips", "animals", "national"),
    ],
    "Crash Course Kids": [
        ("earth-science", "Earth Science", "science", "earth weather water"),
        ("space", "Space & Gravity", "science", "space sun star gravity"),
        ("engineering", "Engineering Design", "science", "engineer design"),
        ("physics", "Matter & Energy", "science", "matter energy force"),
        ("ecosystems", "Food Chains & Ecosystems", "animals", "food chain animal"),
        ("life-science", "Life Science", "science", "life plant"),
        ("physical-science", "Properties of Matter", "science", "matter"),
        ("stem", "Grade-School STEM", "science", "science"),
        ("homeschool", "Homeschool Science", "science", "crash course"),
        ("elementary", "Ages 6–10 Lessons", "science", "kids"),
        ("safe-videos", "Safe Crash Course Kids", "science", "crash"),
    ],
    "Mystery Doug": [
        ("science", "Weekly Science Mysteries", "science", "why how science"),
        ("nature", "Nature Mysteries", "science", "nature earth"),
        ("animals", "Animal Mysteries", "animals", "animal dog bird"),
        ("space", "Space & Sky Questions", "science", "sky moon star"),
        ("human-body", "Body Questions", "science", "body"),
        ("inventions", "How Things Are Made", "science", "made invent"),
        ("weather", "Weather & Seasons", "science", "weather snow rain"),
        ("classroom", "Classroom Curiosity", "science", "mystery"),
        ("stem", "Critical Thinking STEM", "science", "doug"),
        ("elementary", "Ages 6–10 Wonder", "science", "question"),
        ("safe-videos", "Safe Mystery Doug Clips", "science", "mystery"),
    ],
    "Homeschool Pop": [
        ("history", "World & US History", "stories", "history"),
        ("geography", "States & Geography", "science", "geography map state"),
        ("math", "Elementary Math", "numbers", "math number"),
        ("science", "Elementary Science", "science", "science planet"),
        ("animals", "Animal Facts", "animals", "animal"),
        ("space", "Solar System Facts", "science", "planet space"),
        ("reading", "Language & Grammar", "letters", "word grammar"),
        ("homeschool", "Homeschool Unit Studies", "science", "homeschool"),
        ("civics", "Government & Landmarks", "stories", "president landmark"),
        ("elementary", "Ages 6–10 Lessons", "stories", "kids"),
        ("safe-videos", "Safe Homeschool Pop", "stories", "homeschool"),
    ],
    "Free School": [
        ("history", "Historical Figures", "stories", "history"),
        ("art-history", "Famous Artists & Art", "drawing", "art paint"),
        ("music-history", "Classical Composers", "music", "music composer"),
        ("science", "Nature & Science", "science", "science earth"),
        ("animals", "Wildlife Studies", "animals", "animal bird"),
        ("space", "Astronomy & Planets", "science", "space planet"),
        ("literature", "Classic Stories & Poetry", "stories", "story poem"),
        ("geography", "World Landmarks", "science", "world"),
        ("homeschool", "Calm Homeschool Lessons", "stories", "free school"),
        ("elementary", "Ages 6–10 Enrichment", "stories", "learn"),
        ("safe-videos", "Safe Free School Clips", "stories", "free school"),
    ],
    "Science Max": [
        ("experiments", "Giant STEM Experiments", "science", "experiment"),
        ("physics", "Forces, Motion & Flight", "science", "force flight rocket"),
        ("chemistry", "Reactions & Mixtures", "science", "reaction chemical"),
        ("engineering", "Build & Design Challenges", "science", "build bridge"),
        ("electricity", "Magnets & Electricity", "science", "magnet electric"),
        ("water", "Water & Pressure Science", "science", "water"),
        ("sound", "Sound & Light Waves", "science", "sound light"),
        ("stem", "Hands-On STEM", "science", "science max"),
        ("homeschool", "Science Fair Ideas", "science", "science"),
        ("elementary", "Ages 6–10 Lab Fun", "science", "max"),
        ("safe-videos", "Safe Science Max Episodes", "science", "science max"),
    ],
    "NASA Space Place": [
        ("planets", "Planets of the Solar System", "science", "planet mars jupiter"),
        ("solar-system", "Our Solar System", "science", "solar system sun"),
        ("space", "Space Exploration", "science", "space"),
        ("earth", "Earth From Space", "science", "earth climate"),
        ("moon", "Moon & Eclipses", "science", "moon eclipse"),
        ("rockets", "Rockets & Telescopes", "science", "rocket telescope"),
        ("stars", "Stars & Galaxies", "science", "star galaxy"),
        ("astronomy", "Astronomy for Kids", "science", "nasa"),
        ("stem", "Space STEM Explainers", "science", "nasa"),
        ("elementary", "Ages 6–10 Space Club", "science", "space"),
        ("safe-videos", "Safe NASA Kids Clips", "science", "nasa"),
    ],
    "Operation Ouch": [
        ("human-body", "Human Body Explorers", "science", "body"),
        ("bones", "Bones & Skeletons", "science", "bone skeleton"),
        ("brain", "Brain & Senses", "science", "brain eye ear"),
        ("heart", "Heart & Blood", "science", "heart blood"),
        ("digestion", "Food & Digestion", "science", "food stomach"),
        ("germs", "Germs & Immune System", "science", "germ"),
        ("first-aid", "Hospitals & First Aid", "science", "cast hospital"),
        ("biology", "Kid-Friendly Biology", "science", "biology"),
        ("experiments", "Medical Experiments", "science", "experiment"),
        ("elementary", "Ages 6–10 Anatomy", "science", "ouch"),
        ("safe-videos", "Safe Operation Ouch Clips", "science", "operation"),
    ],
    # Age 8-10+ channels (minAge 8 — NO 2-5/toddler facets)
    "Mark Rober": [
        ("engineering", "Creative Engineering Builds", "science", "build engineer"),
        ("science", "Backyard Science", "science", "science"),
        ("inventions", "Inventions & Prototypes", "science", "invent robot"),
        ("backyard-builds", "Backyard Experiments", "science", "experiment"),
        ("physics", "Physics in Action", "science", "physics"),
        ("stem", "STEM Problem Solving", "science", "stem"),
        ("animals", "Clever Animal Science", "animals", "squirrel shark"),
        ("space", "Space & Rockets", "science", "space egg drop"),
        ("ages-8-10", "Ages 8–10+ Favorites", "science", "mark rober"),
        ("older-kids", "Older Kids Discovery", "science", "rober"),
        ("safe-videos", "Safe Mark Rober Videos", "science", "mark rober"),
    ],
    "MinuteEarth": [
        ("earth-science", "Earth Science Stories", "science", "earth"),
        ("animals", "Animal Evolution & Facts", "animals", "animal mammal"),
        ("biology", "Biology & Genetics", "science", "biology"),
        ("ecosystems", "Ecosystems & Forests", "science", "forest ocean"),
        ("climate", "Weather & Climate", "science", "climate rain"),
        ("nature", "Nature Mysteries", "science", "nature"),
        ("evolution", "Why Nature Looks Like This", "animals", "why"),
        ("science", "Quick Illustrated Science", "science", "science"),
        ("ages-8-10", "Ages 8–10+ Explainers", "science", "minuteearth"),
        ("older-kids", "Older Kids Science", "science", "earth"),
        ("safe-videos", "Safe MinuteEarth Clips", "science", "minuteearth"),
    ],
    # Age 10+ channel (minAge 10 — strictly 10+ & parent preview)
    "TED-Ed": [
        ("history", "World History Lessons (10+)", "stories", "history"),
        ("science", "Deep Science Explainers (10+)", "science", "science"),
        ("riddles", "Logic Riddles & Puzzles (10+)", "numbers", "riddle puzzle"),
        ("math-puzzles", "Math Paradoxes (10+)", "numbers", "math"),
        ("biology", "Biology & Medicine (10+)", "science", "biology body"),
        ("space", "Astrophysics & Space (10+)", "science", "space"),
        ("critical-thinking", "Critical Thinking (10+)", "stories", "why how"),
        ("literature", "Mythology & Literature (10+)", "stories", "myth story"),
        ("ages-10-plus", "Ages 10+ Hand-Picked", "science", "ted"),
        ("parent-preview", "Parent-Previewed 10+ Picks", "stories", "ted-ed"),
        ("curated-lessons", "Curated Animated Lessons (10+)", "science", "ted"),
    ],
}


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


def format_age_badge(channel: dict[str, Any]) -> str:
    min_age = int(channel.get("minAge") or 2)
    groups = channel.get("ageGroups") or []
    if channel.get("ageNote"):
        return str(channel["ageNote"])
    if min_age >= 10:
        return "Age 10+ hand-picked with parent preview"
    if min_age >= 8:
        return "Ages 8–10+"
    if groups == ["2-5"]:
        return "Ages 2–5 Nursery"
    if groups == ["6-10"]:
        return "Ages 6–10"
    return "Ages 2–10"


def format_video_age_info(video: dict[str, Any]) -> tuple[str, str, str]:
    min_age = int(video.get("minAge") or 2)
    groups = video.get("ageGroups") or []
    if min_age >= 10:
        return "Age 10+ (Parent Preview)", "age-6-10", "older kids ages 10+ with parent preview"
    if min_age >= 8:
        return "Ages 8–10+", "age-6-10", "curious viewers ages 8–10+"
    if groups == ["2-5"]:
        return "Ages 2–5", "age-2-5", "nursery and preschool viewers ages 2–5"
    if groups == ["6-10"]:
        return "Ages 6–10", "age-6-10", "elementary viewers ages 6–10"
    return "Ages 2–5 & 6–10", "age-2-5", "preschoolers and older kids ages 2–10"


def match_topic(video: dict[str, Any], topic: dict[str, Any]) -> bool:
    if int(video.get("minAge") or 0) >= 10:
        return False
    if video.get("channelName") in topic["channels"]:
        return True
    if video.get("olderCategory") in topic["older_categories"]:
        return True
    if video.get("ogCategory") in topic["og_categories"]:
        return True
    return bool(topic["keywords"].search(str(video.get("title") or "")))


def primary_topic_for_video(video: dict[str, Any]) -> dict[str, Any]:
    priority_order = ["drawing", "numbers", "letters", "animals", "music", "science", "stories"]
    title = str(video.get("title") or "")
    cname = str(video.get("channelName") or "")
    older_cat = str(video.get("olderCategory") or "")
    og_cat = str(video.get("ogCategory") or "")

    for slug in priority_order:
        t = TOPIC_BY_SLUG[slug]
        if cname in t["channels"] or older_cat in t["older_categories"] or og_cat in t["og_categories"]:
            return t
    for slug in priority_order:
        t = TOPIC_BY_SLUG[slug]
        if t["keywords"].search(title):
            return t

    fallback_map = {
        "Science": "science",
        "Drawing": "drawing",
        "Music": "music",
        "Stories": "stories",
        "History": "stories",
    }
    return TOPIC_BY_SLUG[fallback_map.get(older_cat, "stories")]


def build_header_and_nav(root_prefix: str, seo_kind: str, seo_slug: str) -> str:
    e = html.escape
    topic_links_html = "\n        ".join(
        f'<a href="{root_prefix}topics/{t["slug"]}/" '
        f'class="seo-topic-chip{" is-current" if seo_kind == "topic" and seo_slug == t["slug"] else ""}">'
        f'{t["emoji"]} {e(t["name"])}</a>'
        for t in TOPICS
    )
    return f"""    <header class="site-header" role="banner" data-clarity-mask="true">
      <div class="header-inner">
        <a href="{root_prefix}" id="brand-logo" class="brand-logo" aria-label="Kids.tube Home"></a>

        <nav class="seo-header-nav" aria-label="Primary navigation">
          <a href="{root_prefix}" class="seo-nav-pill">🏠 All Safe Videos</a>
          <a href="{root_prefix}age-2-5/" class="seo-nav-pill{" is-current" if seo_kind == "age" and seo_slug == "2-5" else ""}">🧸 Ages 2–5</a>
          <a href="{root_prefix}age-6-10/" class="seo-nav-pill{" is-current" if seo_kind == "age" and seo_slug == "6-10" else ""}">🚀 Ages 6–10</a>
        </nav>
      </div>
    </header>

    <nav class="category-nav" aria-label="Topic collections">
      <div class="seo-topic-strip">
        {topic_links_html}
      </div>
    </nav>"""


def render_collection_page_html(
    *,
    root_prefix: str,
    canonical_path: str,
    title: str,
    meta_description: str,
    h1_text: str,
    intro_text: str,
    breadcrumb_label: str,
    breadcrumb_parent_label: str | None,
    breadcrumb_parent_href: str | None = None,
    age_mode: str,
    seo_kind: str,
    seo_slug: str,
    channel_id: str = "",
    topic_slug: str = "",
    keyword_query: str = "",
    exact_age: int | None = None,
    badges: list[tuple[str, str]],
    matched_count: int,
    all_channels: list[dict[str, Any]],
) -> str:
    canonical_url = f"{CANONICAL_ORIGIN}{canonical_path}"
    e = html.escape
    header_html = build_header_and_nav(root_prefix, seo_kind, seo_slug)

    badges_html = "\n          ".join(
        f'<span class="seo-badge{f" {cls}" if cls else ""}">{e(label)}</span>'
        for label, cls in badges
    )

    channel_links_html = "\n          ".join(
        f'<a href="{root_prefix}channels/{slugify(ch["name"])}/" class="seo-directory-link">{e(ch["name"])}</a>'
        for ch in all_channels
    )

    if breadcrumb_parent_label and breadcrumb_parent_href:
        crumb_parent = f'<span aria-hidden="true">/</span><a href="{e(breadcrumb_parent_href)}">{e(breadcrumb_parent_label)}</a>'
    elif breadcrumb_parent_label:
        crumb_parent = f'<span aria-hidden="true">/</span><span>{e(breadcrumb_parent_label)}</span>'
    else:
        crumb_parent = ""

    exact_age_attr = f'\n    data-exact-age="{exact_age}"' if exact_age is not None else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="referrer" content="strict-origin-when-cross-origin">
  <title>{e(title)}</title>
  <meta name="description" content="{e(meta_description)}">
  <link rel="canonical" href="{e(canonical_url)}">
  <link rel="stylesheet" href="{root_prefix}styles/main.css">
</head>
<body data-clarity-mask="true">
  <div
    id="app"
    data-age-mode="{e(age_mode)}"
    data-seo-kind="{e(seo_kind)}"
    data-seo-slug="{e(seo_slug)}"
    data-channel-id="{e(channel_id)}"
    data-topic-slug="{e(topic_slug)}"
    data-keyword-query="{e(keyword_query)}"{exact_age_attr}
    data-root-prefix="{e(root_prefix)}"
    data-clarity-mask="true"
  >
{header_html}

    <main class="main-content" role="main" data-clarity-mask="true">
      <section class="seo-hero" aria-labelledby="seo-page-title">
        <div class="seo-breadcrumbs">
          <a href="{root_prefix}">Kids.tube Home</a>
          {crumb_parent}
          <span aria-hidden="true">/</span>
          <span>{e(breadcrumb_label)}</span>
        </div>
        <h1 id="seo-page-title" class="seo-heading">{e(h1_text)}</h1>
        <p class="seo-description">{e(intro_text)}</p>
        <div class="seo-meta-badges">
          <span id="seo-video-count" class="seo-badge seo-badge--accent">{matched_count} safe video{"s" if matched_count == 1 else "s"}</span>
          {badges_html}
          <span class="seo-badge">No Ads &bull; No Shorts &bull; No Comments</span>
        </div>
      </section>

      <section aria-label="Curated safe videos">
        <div id="video-grid" class="video-grid" data-clarity-mask="true"></div>
      </section>

      <aside class="seo-directory" aria-label="Browse all 30 safe channels">
        <h2 class="seo-directory-title">Explore All 30 Allow-Listed Safe Channels</h2>
        <div class="seo-directory-links">
          {channel_links_html}
        </div>
      </aside>
    </main>

    <footer class="site-footer" data-clarity-mask="true">
      <p class="footer-note">
        Kids.tube &bull; Curated allow-list only &bull; Privacy-safe youtube-nocookie.com playback &bull;
        <a href="{root_prefix}privacy/" class="footer-link">Privacy Policy</a>
      </p>
    </footer>

    <div
      id="player-modal"
      class="modal player-modal"
      role="dialog"
      aria-modal="true"
      aria-label="Video Player"
      data-clarity-mask="true"
      hidden
    ></div>

    <div
      id="report-modal"
      class="modal report-modal"
      role="dialog"
      aria-modal="true"
      aria-label="Report a video"
      data-clarity-mask="true"
      hidden
    ></div>
  </div>

  <script type="module" src="{root_prefix}src/components/seoPage.js"></script>
</body>
</html>
"""


def render_video_blog_page_html(
    *,
    video: dict[str, Any],
    video_slug: str,
    channel_info: dict[str, Any],
    topic_info: dict[str, Any],
    related_videos: list[tuple[dict[str, Any], str]],
) -> str:
    root_prefix = "../../"
    canonical_path = f"/videos/{video_slug}/"
    canonical_url = f"{CANONICAL_ORIGIN}{canonical_path}"
    e = html.escape

    vid = str(video["id"])
    vtitle = str(video["title"])
    cname = str(video["channelName"])
    ch_slug = slugify(cname)
    duration = str(video["duration"])
    min_age = int(video.get("minAge") or 2)
    age_short, age_slug, age_phrase = format_video_age_info(video)
    older_cat = str(video.get("olderCategory") or topic_info["name"])
    og_cat = str(video.get("ogCategory") or "")
    cat_label = older_cat if not og_cat or og_cat == older_cat else f"{older_cat} / {og_cat}"

    title_tag = f"{vtitle} — {cname} | Kids.tube"
    meta_desc = (
        f'Watch "{vtitle}" by {cname} ({duration}, {age_short}) on Kids.tube. '
        f"Curated {topic_info['name'].lower()} video with zero ads, zero Shorts, and youtube-nocookie playback."
    )

    ch_desc = str(channel_info.get("description") or f"{cname} offers trusted English kids programming.").strip()
    if min_age >= 10:
        safety_line = (
            "Hand-picked for ages 10+ with parent preview recommended before younger siblings watch. "
            "Plays inside a privacy-safe youtube-nocookie.com embed with autoplay and related videos off."
        )
    elif min_age >= 8:
        safety_line = (
            "Tailored for ages 8–10+ curious learners with zero ads, zero Shorts, and no comment sections. "
            "Embedded via youtube-nocookie.com with autoplay disabled."
        )
    else:
        safety_line = (
            "Plays in a distraction-free youtube-nocookie.com frame with autoplay disabled, "
            "no related video rabbit holes, no ads, and no comments."
        )

    parent_line_1 = f'"{vtitle}" is a {duration} English video from {cname}, curated for {age_phrase}.'
    parent_line_2 = f"{ch_desc} Filed under {cat_label} for families seeking {topic_info['topic_phrase']}."

    age_mode = "6-10"
    header_html = build_header_and_nav(root_prefix, "video", video_slug)

    related_cards_html = "\n          ".join(
        f"""<a href="{root_prefix}videos/{e(rel_slug)}/" class="video-related-card">
            <div class="video-related-body">
              <h3 class="video-related-title">{e(rel_v['title'])}</h3>
              <span class="video-related-meta">{e(rel_v['channelName'])} &bull; {e(rel_v['duration'])}</span>
            </div>
          </a>"""
        for rel_v, rel_slug in related_videos
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="referrer" content="strict-origin-when-cross-origin">
  <title>{e(title_tag)}</title>
  <meta name="description" content="{e(meta_desc)}">
  <link rel="canonical" href="{e(canonical_url)}">
  <link rel="stylesheet" href="{root_prefix}styles/main.css">
</head>
<body data-clarity-mask="true">
  <div
    id="app"
    data-age-mode="{age_mode}"
    data-seo-kind="video"
    data-seo-slug="{e(video_slug)}"
    data-channel-id="{e(str(video['channelId']))}"
    data-root-prefix="{root_prefix}"
    data-clarity-mask="true"
  >
{header_html}

    <main class="main-content" role="main" data-clarity-mask="true">
      <article class="video-blog-card" aria-labelledby="seo-page-title">
        <div class="seo-breadcrumbs">
          <a href="{root_prefix}">Kids.tube Home</a>
          <span aria-hidden="true">/</span>
          <a href="{root_prefix}channels/{e(ch_slug)}/">{e(cname)}</a>
          <span aria-hidden="true">/</span>
          <span>{e(vtitle)}</span>
        </div>

        <h1 id="seo-page-title" class="seo-heading">{e(vtitle)}</h1>

        <div class="video-blog-facts">
          <a href="{root_prefix}channels/{e(ch_slug)}/" class="video-blog-fact">📺 Channel: {e(cname)}</a>
          <a href="{root_prefix}{e(age_slug)}/" class="video-blog-fact">🧒 Age: {e(age_short)}</a>
          <span class="video-blog-fact">⏱️ Duration: {e(duration)}</span>
          <a href="{root_prefix}topics/{e(topic_info['slug'])}/" class="video-blog-fact">{topic_info['emoji']} Category: {e(cat_label)}</a>
        </div>

        <div class="video-blog-stage" data-clarity-mask="true">
          <iframe
            class="video-blog-iframe"
            src="https://www.youtube-nocookie.com/embed/{e(vid)}?autoplay=0&amp;rel=0&amp;modestbranding=1"
            title="{e(vtitle)} — {e(cname)}"
            allow="encrypted-media; picture-in-picture; fullscreen"
            allowfullscreen
            referrerpolicy="strict-origin-when-cross-origin"
            loading="lazy"
            data-clarity-mask="true"
          ></iframe>
        </div>

        <p class="seo-description">{e(parent_line_1)} {e(parent_line_2)}</p>
        <p class="seo-description">{e(safety_line)}</p>

        <div class="seo-meta-badges">
          <span class="seo-badge seo-badge--accent">Safe Static Allow-List</span>
          <span class="seo-badge">No Ads &bull; No Shorts &bull; No Comments</span>
          <span class="seo-badge">youtube-nocookie.com (autoplay=0, rel=0)</span>
          <button
            id="report-video-btn"
            type="button"
            class="video-blog-report-btn"
            data-video-id="{e(vid)}"
            data-video-title="{e(vtitle)}"
            data-channel-name="{e(cname)}"
          >
            🚩 Report a video
          </button>
        </div>
      </article>

      <section class="video-related-section" aria-label="More safe videos from {e(cname)}">
        <h2 class="video-related-heading">More Safe Videos from {e(cname)}</h2>
        <div class="video-related-grid">
          {related_cards_html}
        </div>
      </section>
    </main>

    <footer class="site-footer" data-clarity-mask="true">
      <p class="footer-note">
        Kids.tube &bull; Curated allow-list only &bull; Privacy-safe youtube-nocookie.com playback &bull;
        <a href="{root_prefix}privacy/" class="footer-link">Privacy Policy</a>
      </p>
    </footer>

    <div
      id="report-modal"
      class="modal report-modal"
      role="dialog"
      aria-modal="true"
      aria-label="Report a video"
      data-clarity-mask="true"
      hidden
    ></div>
  </div>

  <script type="module" src="{root_prefix}src/components/seoPage.js"></script>
</body>
</html>
"""


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def clean_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def main() -> int:
    channels_data = json.loads(CHANNELS_PATH.read_text(encoding="utf-8"))
    allowlist_data = json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))

    channels: list[dict[str, Any]] = channels_data.get("channels") or []
    videos: list[dict[str, Any]] = allowlist_data.get("videos") or []

    if len(channels) != 30:
        raise RuntimeError(f"Expected 30 channels in data/channels.json, found {len(channels)}")
    if len(videos) != 600:
        raise RuntimeError(f"Expected 600 videos in data/allowlist.json, found {len(videos)}")

    channel_by_id = {ch["id"]: ch for ch in channels}

    clean_dir(ROOT_DIR / "channels")
    clean_dir(ROOT_DIR / "topics")
    clean_dir(ROOT_DIR / "videos")
    clean_dir(ROOT_DIR / "guides")
    for kw in ROOT_KEYWORD_PAGES:
        clean_dir(ROOT_DIR / kw["slug"])

    sitemap_urls: list[str] = [f"{CANONICAL_ORIGIN}/", f"{CANONICAL_ORIGIN}/privacy/"]
    seen_titles: set[str] = {"Privacy Policy — Kids.tube"}
    seen_descs: set[str] = {
        "Kids.tube family privacy policy: zero login, zero cookies, zero child tracking, browser-only preferences, youtube-nocookie playback, and masked-only diagnostics."
    }
    seen_h1s: set[str] = {"Kids.tube Privacy Policy"}
    used_guide_slugs: set[str] = set()

    def register_seo_meta(label: str, t: str, d: str, h1: str) -> None:
        if t in seen_titles:
            raise RuntimeError(f"Duplicate <title> for {label}: {t}")
        if d in seen_descs:
            raise RuntimeError(f"Duplicate meta description for {label}: {d}")
        if h1 in seen_h1s:
            raise RuntimeError(f"Duplicate <h1> for {label}: {h1}")
        seen_titles.add(t)
        seen_descs.add(d)
        seen_h1s.add(h1)

    # 1. Age pages (2)
    age_configs = [
        {
            "dir": "age-2-5",
            "slug": "2-5",
            "age_mode": "2-5",
            "title": "Safe Nursery & Preschool Videos (Ages 2–5) — Kids.tube",
            "meta_desc": (
                "Calm, distraction-free English videos for toddlers and preschoolers ages 2 to 5 "
                "featuring Ms Rachel, Bluey Official, Sesame Street, Numberblocks, and Daniel Tiger."
            ),
            "h1": "Ages 2–5 Nursery & Preschool Safe Videos",
            "intro": (
                "Designed for little eyes and early learners with large picture-first cards, "
                "no search clutter, and gentle shows from Ms Rachel, Bluey Official, Sesame Street, "
                "Numberblocks, Alphablocks, Super Simple Songs, and Daniel Tiger. Excludes 10+ channels."
            ),
            "breadcrumb": "Ages 2–5",
            "matched": [
                v for v in videos
                if "2-5" in (v.get("ageGroups") or []) and int(v.get("minAge") or 2) < 10
            ],
            "badges": [
                ("18,590+ Core Nursery Catalog", "seo-badge--accent"),
                ("Picture-First 2-Card Layout", ""),
            ],
        },
        {
            "dir": "age-6-10",
            "slug": "6-10",
            "age_mode": "6-10",
            "title": "Safe Educational Videos for Kids (Ages 6–10) — Kids.tube",
            "meta_desc": (
                "Curated elementary science, drawing, history, stories, and music videos for "
                "kids ages 6 to 10 from SciShow Kids, NatGeo Kids, Art for Kids Hub, and NASA."
            ),
            "h1": "Ages 6–10 Elementary Discovery & Learning Videos",
            "intro": (
                "Inspire school-age curiosity across science, drawing, world history, read-aloud "
                "stories, and music from SciShow Kids, National Geographic Kids, Art for Kids Hub, "
                "Science Max, NASA Space Place, Operation Ouch, Mark Rober, and MinuteEarth."
            ),
            "breadcrumb": "Ages 6–10",
            "matched": [
                v for v in videos
                if "6-10" in (v.get("ageGroups") or []) and int(v.get("minAge") or 6) < 10
            ],
            "badges": [
                ("12,356+ Core Elementary Catalog", "seo-badge--accent"),
                ("4-Column Discovery Grid", ""),
            ],
        },
    ]

    for cfg in age_configs:
        out_path = ROOT_DIR / cfg["dir"] / "index.html"
        canonical_path = f"/{cfg['dir']}/"
        sitemap_urls.append(f"{CANONICAL_ORIGIN}{canonical_path}")
        register_seo_meta(canonical_path, cfg["title"], cfg["meta_desc"], cfg["h1"])
        html_doc = render_collection_page_html(
            root_prefix="../",
            canonical_path=canonical_path,
            title=cfg["title"],
            meta_description=cfg["meta_desc"],
            h1_text=cfg["h1"],
            intro_text=cfg["intro"],
            breadcrumb_label=cfg["breadcrumb"],
            breadcrumb_parent_label=None,
            age_mode=cfg["age_mode"],
            seo_kind="age",
            seo_slug=cfg["slug"],
            badges=cfg["badges"],
            matched_count=len(cfg["matched"]),
            all_channels=channels,
        )
        write_text(out_path, html_doc)

    # 2. Topic pages (7)
    for topic in TOPICS:
        slug = topic["slug"]
        out_path = ROOT_DIR / "topics" / slug / "index.html"
        canonical_path = f"/topics/{slug}/"
        sitemap_urls.append(f"{CANONICAL_ORIGIN}{canonical_path}")
        matched = [v for v in videos if match_topic(v, topic)]
        t_title = f"{topic['headline']} — Kids.tube"
        t_h1 = f"{topic['emoji']} {topic['headline']}"
        register_seo_meta(canonical_path, t_title, topic["meta_desc"], t_h1)
        html_doc = render_collection_page_html(
            root_prefix="../../",
            canonical_path=canonical_path,
            title=t_title,
            meta_description=topic["meta_desc"],
            h1_text=t_h1,
            intro_text=topic["intro"],
            breadcrumb_label=topic["name"],
            breadcrumb_parent_label="Topics",
            age_mode="6-10",
            seo_kind="topic",
            seo_slug=slug,
            topic_slug=slug,
            badges=[
                (f"Topic: {topic['name']}", "seo-badge--accent"),
                ("English Only • 3+ Min Videos", ""),
            ],
            matched_count=len(matched),
            all_channels=channels,
        )
        write_text(out_path, html_doc)

    # 3. Channel pages (30)
    for ch in channels:
        cname = ch["name"]
        slug = slugify(cname)
        out_path = ROOT_DIR / "channels" / slug / "index.html"
        canonical_path = f"/channels/{slug}/"
        sitemap_urls.append(f"{CANONICAL_ORIGIN}{canonical_path}")

        cid = ch["id"]
        matched = [v for v in videos if v.get("channelId") == cid]
        age_label = format_age_badge(ch)
        core_count = int(ch.get("coreVideoCount") or 0)
        tier_label = "Core Channel" if ch.get("tier") == "core" else "Bonus Safe Channel"

        title = f"{cname} Safe Kids Videos ({age_label}) — Kids.tube"
        meta_desc = (
            f"Watch curated, ad-free {cname} videos ({age_label}) on Kids.tube. "
            f"{ch['description']} {core_count:,} safe catalog videos with zero Shorts or autoplay."
        )
        h1_text = f"{cname} — Safe Kids Videos"
        intro = (
            f"{ch['description']} Approved for {age_label} ({tier_label}, "
            f"{core_count:,} videos in the channel catalog). Every video plays via "
            f"privacy-safe youtube-nocookie.com with autoplay disabled."
        )
        badges: list[tuple[str, str]] = [
            (age_label, "seo-badge--warn" if int(ch.get("minAge") or 2) >= 8 else "seo-badge--accent"),
            (f"{tier_label} • {core_count:,} Catalog", ""),
        ]

        register_seo_meta(canonical_path, title, meta_desc, h1_text)
        html_doc = render_collection_page_html(
            root_prefix="../../",
            canonical_path=canonical_path,
            title=title,
            meta_description=meta_desc,
            h1_text=h1_text,
            intro_text=intro,
            breadcrumb_label=cname,
            breadcrumb_parent_label="Channels",
            age_mode="6-10",
            seo_kind="channel",
            seo_slug=slug,
            channel_id=cid,
            badges=badges,
            matched_count=len(matched),
            all_channels=channels,
        )
        write_text(out_path, html_doc)

    # 4. Root keyword pages (15)
    for kw in ROOT_KEYWORD_PAGES:
        slug = kw["slug"]
        out_path = ROOT_DIR / slug / "index.html"
        canonical_path = f"/{slug}/"
        sitemap_urls.append(f"{CANONICAL_ORIGIN}{canonical_path}")

        age_mode = kw["age_mode"]
        topic_slug = kw["topic_slug"]
        age_pool = [
            v for v in videos
            if age_mode in (v.get("ageGroups") or []) and int(v.get("minAge") or 2) < 10
        ]
        tokens = [tok for tok in kw["query"].lower().split() if len(tok) >= 2]
        direct = [
            v for v in age_pool
            if any(tok in f"{v['title']} {v['channelName']}".lower() for tok in tokens)
        ]
        matched_count = max(len(direct), min(len(age_pool), 24))

        register_seo_meta(canonical_path, kw["title"], kw["meta_desc"], kw["h1"])
        html_doc = render_collection_page_html(
            root_prefix="../",
            canonical_path=canonical_path,
            title=kw["title"],
            meta_description=kw["meta_desc"],
            h1_text=kw["h1"],
            intro_text=kw["intro"],
            breadcrumb_label=kw["h1"],
            breadcrumb_parent_label="Learning Guides",
            age_mode=age_mode,
            seo_kind="keyword",
            seo_slug=slug,
            topic_slug=topic_slug,
            keyword_query=kw["query"],
            badges=[
                (kw["badge"], "seo-badge--accent"),
                ("3+ Min Allow-Listed Videos", ""),
            ],
            matched_count=matched_count,
            all_channels=channels,
        )
        write_text(out_path, html_doc)

    # 5. Age + Topic & Exact-Age Guides under /guides/ (41)
    for g_slug, age_mode, exact_age, topic_slug, query, h1_text, desc_text in AGE_TOPIC_AND_GRADE_GUIDES:
        if g_slug in used_guide_slugs:
            raise RuntimeError(f"Duplicate guide slug: {g_slug}")
        used_guide_slugs.add(g_slug)

        out_path = ROOT_DIR / "guides" / g_slug / "index.html"
        canonical_path = f"/guides/{g_slug}/"
        sitemap_urls.append(f"{CANONICAL_ORIGIN}{canonical_path}")

        title = f"{h1_text} | Kids.tube"
        meta_desc = f"{desc_text} Watch 3+ minute English videos with zero ads, zero Shorts, and youtube-nocookie playback on Kids.tube."
        age_label = f"Age {exact_age}" if exact_age is not None else ("Ages 2–5" if age_mode == "2-5" else "Ages 6–10")
        intro = (
            f"{desc_text} Every selection comes strictly from Kids.tube's 30-channel English allow-list "
            f"with Shorts, toy unboxing, and comment sections removed."
        )

        age_pool = [
            v for v in videos
            if age_mode in (v.get("ageGroups") or [])
            and int(v.get("minAge") or 2) < 10
            and (exact_age is None or int(v.get("minAge") or 2) <= exact_age)
        ]
        matched_count = min(len(age_pool), 24) if age_pool else 20

        register_seo_meta(canonical_path, title, meta_desc, h1_text)
        html_doc = render_collection_page_html(
            root_prefix="../../",
            canonical_path=canonical_path,
            title=title,
            meta_description=meta_desc,
            h1_text=h1_text,
            intro_text=intro,
            breadcrumb_label=h1_text,
            breadcrumb_parent_label=age_label,
            breadcrumb_parent_href=f"../../age-{age_mode}/",
            age_mode=age_mode,
            seo_kind="guide",
            seo_slug=g_slug,
            topic_slug=topic_slug,
            keyword_query=query,
            exact_age=exact_age,
            badges=[
                (age_label, "seo-badge--accent"),
                (f"Topic: {TOPIC_BY_SLUG[topic_slug]['name']}", ""),
            ],
            matched_count=matched_count,
            all_channels=channels,
        )
        write_text(out_path, html_doc)

    # 6. Channel + Topic / Age Combo Guides under /guides/ (330)
    channel_combo_count = 0
    for ch in channels:
        cname = ch["name"]
        ch_slug = slugify(cname)
        cid = ch["id"]
        facets = CHANNEL_FACET_MAP.get(cname)
        if not facets:
            raise RuntimeError(f"Missing CHANNEL_FACET_MAP entry for '{cname}'")

        min_age = int(ch.get("minAge") or 2)
        groups = ch.get("ageGroups") or []
        age_label = format_age_badge(ch)
        ch_videos = [v for v in videos if v.get("channelId") == cid]

        # Enforce strict age safety: TED-Ed / Mark Rober / MinuteEarth / 6-10 channels never get 2-5 mode
        for facet_slug, facet_label, topic_slug, query in facets:
            g_slug = f"{ch_slug}-{facet_slug}"
            if g_slug in used_guide_slugs:
                raise RuntimeError(f"Duplicate combo guide slug: {g_slug}")
            used_guide_slugs.add(g_slug)

            if min_age >= 8 or groups == ["6-10"]:
                for bad in ("toddler", "nursery", "preschool", "2-5", "baby"):
                    if bad in facet_slug:
                        raise RuntimeError(f"Age safety violation: '{cname}' paired with '{facet_slug}'")

            if groups == ["2-5"] or "2-5" in facet_slug or "toddler" in facet_slug or "baby" in facet_slug:
                page_age_mode = "2-5" if "2-5" in groups and min_age < 6 else "6-10"
            else:
                page_age_mode = "6-10"

            out_path = ROOT_DIR / "guides" / g_slug / "index.html"
            canonical_path = f"/guides/{g_slug}/"
            sitemap_urls.append(f"{CANONICAL_ORIGIN}{canonical_path}")

            h1_text = f"{cname}: {facet_label}"
            title = f"{cname} — {facet_label} ({age_label}) | Kids.tube"
            meta_desc = (
                f"Watch {cname} {facet_label.lower()} videos ({age_label}) on Kids.tube. "
                f"{ch['description']} Ad-free, Shorts-free, and youtube-nocookie safe."
            )
            intro = (
                f"Explore curated {facet_label.lower()} selections from {cname} ({age_label}). "
                f"{ch['description']} Every clip is 3+ minutes and plays via youtube-nocookie.com with autoplay off."
            )

            register_seo_meta(canonical_path, title, meta_desc, h1_text)
            html_doc = render_collection_page_html(
                root_prefix="../../",
                canonical_path=canonical_path,
                title=title,
                meta_description=meta_desc,
                h1_text=h1_text,
                intro_text=intro,
                breadcrumb_label=facet_label,
                breadcrumb_parent_label=cname,
                breadcrumb_parent_href=f"../../channels/{ch_slug}/",
                age_mode=page_age_mode,
                seo_kind="guide",
                seo_slug=g_slug,
                channel_id=cid,
                topic_slug=topic_slug,
                keyword_query=query,
                badges=[
                    (age_label, "seo-badge--warn" if min_age >= 8 else "seo-badge--accent"),
                    (f"Focus: {facet_label}", ""),
                ],
                matched_count=len(ch_videos),
                all_channels=channels,
            )
            write_text(out_path, html_doc)
            channel_combo_count += 1

    # 7. Individual Video Blog SEO Pages (600)
    used_video_slugs: set[str] = set()
    video_entries: list[tuple[dict[str, Any], str]] = []
    videos_by_channel: dict[str, list[tuple[dict[str, Any], str]]] = {}

    for v in videos:
        base_slug = slugify(str(v["title"]))[:72].strip("-") or str(v["id"]).lower()
        v_slug = base_slug
        if v_slug in used_video_slugs:
            v_slug = f"{base_slug}-{str(v['id']).lower()}"
        used_video_slugs.add(v_slug)
        video_entries.append((v, v_slug))
        videos_by_channel.setdefault(str(v["channelId"]), []).append((v, v_slug))

    for v, v_slug in video_entries:
        out_path = ROOT_DIR / "videos" / v_slug / "index.html"
        canonical_path = f"/videos/{v_slug}/"
        sitemap_urls.append(f"{CANONICAL_ORIGIN}{canonical_path}")

        ch_info = channel_by_id.get(str(v["channelId"]), {})
        topic_info = primary_topic_for_video(v)
        age_short, _, _ = format_video_age_info(v)

        v_title_tag = f"{v['title']} — {v['channelName']} | Kids.tube"
        v_meta_desc = (
            f'Watch "{v["title"]}" by {v["channelName"]} ({v["duration"]}, {age_short}) on Kids.tube. '
            f"Curated {topic_info['name'].lower()} video with zero ads, zero Shorts, and youtube-nocookie playback."
        )
        v_h1 = str(v["title"])
        register_seo_meta(canonical_path, v_title_tag, v_meta_desc, v_h1)

        same_ch = [pair for pair in videos_by_channel.get(str(v["channelId"]), []) if pair[1] != v_slug]
        html_doc = render_video_blog_page_html(
            video=v,
            video_slug=v_slug,
            channel_info=ch_info,
            topic_info=topic_info,
            related_videos=same_ch[:4],
        )
        write_text(out_path, html_doc)

    # 8. sitemap.xml (1,026 URLs)
    url_entries = "\n".join(
        f"  <url>\n    <loc>{html.escape(url)}</loc>\n    <changefreq>weekly</changefreq>\n  </url>"
        for url in sitemap_urls
    )
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_entries}\n"
        "</urlset>\n"
    )
    write_text(ROOT_DIR / "sitemap.xml", sitemap_xml)

    # 9. robots.txt
    robots_txt = (
        "User-agent: *\n"
        "Allow: /\n\n"
        f"Sitemap: {CANONICAL_ORIGIN}/sitemap.xml\n"
    )
    write_text(ROOT_DIR / "robots.txt", robots_txt)

    total_pages = len(seen_h1s)
    print(
        f"Generated {total_pages} SEO pages "
        f"(2 age, 7 topic, 30 channel, {len(ROOT_KEYWORD_PAGES)} keyword, "
        f"{len(AGE_TOPIC_AND_GRADE_GUIDES)} age/grade guides, {channel_combo_count} channel combos, "
        f"{len(video_entries)} video), sitemap.xml ({len(sitemap_urls)} URLs), and robots.txt."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
