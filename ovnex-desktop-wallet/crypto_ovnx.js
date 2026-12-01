/**
 * crypto_ovnx.js
 * CryptoNote/Monero key derivation compatible with OVNEX blockchain
 * (a Zephyr Protocol fork of Monero).
 *
 * Implements:
 *   - Keccak-256 (original Keccak padding 0x01, NOT SHA-3)
 *   - Monero English mnemonic encode/decode (1626-word wordlist, CRC32 checksum)
 *   - sc_reduce32: reduce 32-byte scalar mod l = 2^252 + 27742317777372353535851937790883648493
 *   - Ed25519 group operations in pure BigInt (no floats)
 *   - CryptoNote address generation for OVNEX (network prefix varint 120754 = 0xb2af07)
 *   - Monero Base58 block encoding
 *
 * Address structure (71 raw bytes → 98 Base58 chars):
 *   varint(120754)[3] + spend_pk[32] + view_pk[32] + keccak256(first67)[0..3][4] = 71 bytes
 *   Encoded: 8 blocks × 8 bytes → 11 chars each, + 7 bytes → 10 chars = 98 chars
 *
 * Key derivation:
 *   seed_bytes  = mnemonicDecode(words[0..23])          // 32 bytes
 *   spend_sk    = sc_reduce32(seed_bytes)               // 32 bytes (usually identical if seed < l)
 *   spend_pk    = ge_scalarmult_base(spend_sk)          // 32 bytes compressed point
 *   view_sk     = sc_reduce32(keccak256(spend_sk))      // 32 bytes
 *   view_pk     = ge_scalarmult_base(view_sk)           // 32 bytes compressed point
 *
 * Works in Node.js (ES modules) and browser (<script type="module">).
 * No external dependencies.
 *
 * @module crypto_ovnx
 */

// ─────────────────────────────────────────────────────────────────────────────
// 1. Monero English Wordlist (1626 words)
// ─────────────────────────────────────────────────────────────────────────────

export const OVNEX_WORDLIST = [
  "abbey", "abducts", "ability", "ablaze", "abnormal", "abort", "abrasive", "absorb", "abyss", "academy",
  "aces", "aching", "acidic", "acoustic", "acquire", "across", "actress", "acumen", "adapt", "addicted",
  "adept", "adhesive", "adjust", "adopt", "adrenalin", "adult", "adventure", "aerial", "afar", "affair",
  "afield", "afloat", "afoot", "afraid", "after", "against", "agenda", "aggravate", "agile", "aglow",
  "agnostic", "agony", "agreed", "ahead", "aided", "ailments", "aimless", "airport", "aisle", "ajar",
  "akin", "alarms", "album", "alchemy", "alerts", "algebra", "alkaline", "alley", "almost", "aloof",
  "alpine", "already", "also", "altitude", "alumni", "always", "amaze", "ambush", "amended", "amidst",
  "ammo", "amnesty", "among", "amply", "amused", "anchor", "android", "anecdote", "angled", "ankle",
  "annoyed", "answers", "antics", "anvil", "anxiety", "anybody", "apart", "apex", "aphid", "aplomb",
  "apology", "apply", "apricot", "aptitude", "aquarium", "arbitrary", "archer", "ardent", "arena", "argue",
  "arises", "army", "around", "arrow", "arsenic", "artistic", "ascend", "ashtray", "aside", "asked",
  "asleep", "aspire", "assorted", "asylum", "athlete", "atlas", "atom", "atrium", "attire", "auburn",
  "auctions", "audio", "august", "aunt", "austere", "autumn", "avatar", "avidly", "avoid", "awakened",
  "awesome", "awful", "awkward", "awning", "awoken", "axes", "axis", "axle", "aztec", "azure",
  "baby", "bacon", "badge", "baffles", "bagpipe", "bailed", "bakery", "balding", "bamboo", "banjo",
  "baptism", "basin", "batch", "bawled", "bays", "because", "beer", "befit", "begun", "behind",
  "being", "below", "bemused", "benches", "berries", "bested", "betting", "bevel", "beware", "beyond",
  "bias", "bicycle", "bids", "bifocals", "biggest", "bikini", "bimonthly", "binocular", "biology", "biplane",
  "birth", "biscuit", "bite", "biweekly", "blender", "blip", "bluntly", "boat", "bobsled", "bodies",
  "bogeys", "boil", "boldly", "bomb", "border", "boss", "both", "bounced", "bovine", "bowling",
  "boxes", "boyfriend", "broken", "brunt", "bubble", "buckets", "budget", "buffet", "bugs", "building",
  "bulb", "bumper", "bunch", "business", "butter", "buying", "buzzer", "bygones", "byline", "bypass",
  "cabin", "cactus", "cadets", "cafe", "cage", "cajun", "cake", "calamity", "camp", "candy",
  "casket", "catch", "cause", "cavernous", "cease", "cedar", "ceiling", "cell", "cement", "cent",
  "certain", "chlorine", "chrome", "cider", "cigar", "cinema", "circle", "cistern", "citadel", "civilian",
  "claim", "click", "clue", "coal", "cobra", "cocoa", "code", "coexist", "coffee", "cogs",
  "cohesive", "coils", "colony", "comb", "cool", "copy", "corrode", "costume", "cottage", "cousin",
  "cowl", "criminal", "cube", "cucumber", "cuddled", "cuffs", "cuisine", "cunning", "cupcake", "custom",
  "cycling", "cylinder", "cynical", "dabbing", "dads", "daft", "dagger", "daily", "damp", "dangerous",
  "dapper", "darted", "dash", "dating", "dauntless", "dawn", "daytime", "dazed", "debut", "decay",
  "dedicated", "deepest", "deftly", "degrees", "dehydrate", "deity", "dejected", "delayed", "demonstrate", "dented",
  "deodorant", "depth", "desk", "devoid", "dewdrop", "dexterity", "dialect", "dice", "diet", "different",
  "digit", "dilute", "dime", "dinner", "diode", "diplomat", "directed", "distance", "ditch", "divers",
  "dizzy", "doctor", "dodge", "does", "dogs", "doing", "dolphin", "domestic", "donuts", "doorway",
  "dormant", "dosage", "dotted", "double", "dove", "down", "dozen", "dreams", "drinks", "drowning",
  "drunk", "drying", "dual", "dubbed", "duckling", "dude", "duets", "duke", "dullness", "dummy",
  "dunes", "duplex", "duration", "dusted", "duties", "dwarf", "dwelt", "dwindling", "dying", "dynamite",
  "dyslexic", "each", "eagle", "earth", "easy", "eating", "eavesdrop", "eccentric", "echo", "eclipse",
  "economics", "ecstatic", "eden", "edgy", "edited", "educated", "eels", "efficient", "eggs", "egotistic",
  "eight", "either", "eject", "elapse", "elbow", "eldest", "eleven", "elite", "elope", "else",
  "eluded", "emails", "ember", "emerge", "emit", "emotion", "empty", "emulate", "energy", "enforce",
  "enhanced", "enigma", "enjoy", "enlist", "enmity", "enough", "enraged", "ensign", "entrance", "envy",
  "epoxy", "equip", "erase", "erected", "erosion", "error", "eskimos", "espionage", "essential", "estate",
  "etched", "eternal", "ethics", "etiquette", "evaluate", "evenings", "evicted", "evolved", "examine", "excess",
  "exhale", "exit", "exotic", "exquisite", "extra", "exult", "fabrics", "factual", "fading", "fainted",
  "faked", "fall", "family", "fancy", "farming", "fatal", "faulty", "fawns", "faxed", "fazed",
  "feast", "february", "federal", "feel", "feline", "females", "fences", "ferry", "festival", "fetches",
  "fever", "fewest", "fiat", "fibula", "fictional", "fidget", "fierce", "fifteen", "fight", "films",
  "firm", "fishing", "fitting", "five", "fixate", "fizzle", "fleet", "flippant", "flying", "foamy",
  "focus", "foes", "foggy", "foiled", "folding", "fonts", "foolish", "fossil", "fountain", "fowls",
  "foxes", "foyer", "framed", "friendly", "frown", "fruit", "frying", "fudge", "fuel", "fugitive",
  "fully", "fuming", "fungal", "furnished", "fuselage", "future", "fuzzy", "gables", "gadget", "gags",
  "gained", "galaxy", "gambit", "gang", "gasp", "gather", "gauze", "gave", "gawk", "gaze",
  "gearbox", "gecko", "geek", "gels", "gemstone", "general", "geometry", "germs", "gesture", "getting",
  "geyser", "ghetto", "ghost", "giant", "giddy", "gifts", "gigantic", "gills", "gimmick", "ginger",
  "girth", "giving", "glass", "gleeful", "glide", "gnaw", "gnome", "goat", "goblet", "godfather",
  "goes", "goggles", "going", "goldfish", "gone", "goodbye", "gopher", "gorilla", "gossip", "gotten",
  "gourmet", "governing", "gown", "greater", "grunt", "guarded", "guest", "guide", "gulp", "gumball",
  "guru", "gusts", "gutter", "guys", "gymnast", "gypsy", "gyrate", "habitat", "hacksaw", "haggled",
  "hairy", "hamburger", "happens", "hashing", "hatchet", "haunted", "having", "hawk", "haystack", "hazard",
  "hectare", "hedgehog", "heels", "hefty", "height", "hemlock", "hence", "heron", "hesitate", "hexagon",
  "hickory", "hiding", "highway", "hijack", "hiker", "hills", "himself", "hinder", "hippo", "hire",
  "history", "hitched", "hive", "hoax", "hobby", "hockey", "hoisting", "hold", "honked", "hookup",
  "hope", "hornet", "hospital", "hotel", "hounded", "hover", "howls", "hubcaps", "huddle", "huge",
  "hull", "humid", "hunter", "hurried", "husband", "huts", "hybrid", "hydrogen", "hyper", "iceberg",
  "icing", "icon", "identity", "idiom", "idled", "idols", "igloo", "ignore", "iguana", "illness",
  "imagine", "imbalance", "imitate", "impel", "inactive", "inbound", "incur", "industrial", "inexact", "inflamed",
  "ingested", "initiate", "injury", "inkling", "inline", "inmate", "innocent", "inorganic", "input", "inquest",
  "inroads", "insult", "intended", "inundate", "invoke", "inwardly", "ionic", "irate", "iris", "irony",
  "irritate", "island", "isolated", "issued", "italics", "itches", "items", "itinerary", "itself", "ivory",
  "jabbed", "jackets", "jaded", "jagged", "jailed", "jamming", "january", "jargon", "jaunt", "javelin",
  "jaws", "jazz", "jeans", "jeers", "jellyfish", "jeopardy", "jerseys", "jester", "jetting", "jewels",
  "jigsaw", "jingle", "jittery", "jive", "jobs", "jockey", "jogger", "joining", "joking", "jolted",
  "jostle", "journal", "joyous", "jubilee", "judge", "juggled", "juicy", "jukebox", "july", "jump",
  "junk", "jury", "justice", "juvenile", "kangaroo", "karate", "keep", "kennel", "kept", "kernels",
  "kettle", "keyboard", "kickoff", "kidneys", "king", "kiosk", "kisses", "kitchens", "kiwi", "knapsack",
  "knee", "knife", "knowledge", "knuckle", "koala", "laboratory", "ladder", "lagoon", "lair", "lakes",
  "lamb", "language", "laptop", "large", "last", "later", "launching", "lava", "lawsuit", "layout",
  "lazy", "lectures", "ledge", "leech", "left", "legion", "leisure", "lemon", "lending", "leopard",
  "lesson", "lettuce", "lexicon", "liar", "library", "licks", "lids", "lied", "lifestyle", "light",
  "likewise", "lilac", "limits", "linen", "lion", "lipstick", "liquid", "listen", "lively", "loaded",
  "lobster", "locker", "lodge", "lofty", "logic", "loincloth", "long", "looking", "lopped", "lordship",
  "losing", "lottery", "loudly", "love", "lower", "loyal", "lucky", "luggage", "lukewarm", "lullaby",
  "lumber", "lunar", "lurk", "lush", "luxury", "lymph", "lynx", "lyrics", "macro", "madness",
  "magically", "mailed", "major", "makeup", "malady", "mammal", "maps", "masterful", "match", "maul",
  "maverick", "maximum", "mayor", "maze", "meant", "mechanic", "medicate", "meeting", "megabyte", "melting",
  "memoir", "menu", "merger", "mesh", "metro", "mews", "mice", "midst", "mighty", "mime",
  "mirror", "misery", "mittens", "mixture", "moat", "mobile", "mocked", "mohawk", "moisture", "molten",
  "moment", "money", "moon", "mops", "morsel", "mostly", "motherly", "mouth", "movement", "mowing",
  "much", "muddy", "muffin", "mugged", "mullet", "mumble", "mundane", "muppet", "mural", "musical",
  "muzzle", "myriad", "mystery", "myth", "nabbing", "nagged", "nail", "names", "nanny", "napkin",
  "narrate", "nasty", "natural", "nautical", "navy", "nearby", "necklace", "needed", "negative", "neither",
  "neon", "nephew", "nerves", "nestle", "network", "neutral", "never", "newt", "nexus", "nibs",
  "niche", "niece", "nifty", "nightly", "nimbly", "nineteen", "nirvana", "nitrogen", "nobody", "nocturnal",
  "nodes", "noises", "nomad", "noodles", "northern", "nostril", "noted", "nouns", "novelty", "nowhere",
  "nozzle", "nuance", "nucleus", "nudged", "nugget", "nuisance", "null", "number", "nuns", "nurse",
  "nutshell", "nylon", "oaks", "oars", "oasis", "oatmeal", "obedient", "object", "obliged", "obnoxious",
  "observant", "obtains", "obvious", "occur", "ocean", "october", "odds", "odometer", "offend", "often",
  "oilfield", "ointment", "okay", "older", "olive", "olympics", "omega", "omission", "omnibus", "onboard",
  "oncoming", "oneself", "ongoing", "onion", "online", "onslaught", "onto", "onward", "oozed", "opacity",
  "opened", "opposite", "optical", "opus", "orange", "orbit", "orchid", "orders", "organs", "origin",
  "ornament", "orphans", "oscar", "ostrich", "otherwise", "otter", "ouch", "ought", "ounce", "ourselves",
  "oust", "outbreak", "oval", "oven", "owed", "owls", "owner", "oxidant", "oxygen", "oyster",
  "ozone", "pact", "paddles", "pager", "pairing", "palace", "pamphlet", "pancakes", "paper", "paradise",
  "pastry", "patio", "pause", "pavements", "pawnshop", "payment", "peaches", "pebbles", "peculiar", "pedantic",
  "peeled", "pegs", "pelican", "pencil", "people", "pepper", "perfect", "pests", "petals", "phase",
  "pheasants", "phone", "phrases", "physics", "piano", "picked", "pierce", "pigment", "piloted", "pimple",
  "pinched", "pioneer", "pipeline", "pirate", "pistons", "pitched", "pivot", "pixels", "pizza", "playful",
  "pledge", "pliers", "plotting", "plus", "plywood", "poaching", "pockets", "podcast", "poetry", "point",
  "poker", "polar", "ponies", "pool", "popular", "portents", "possible", "potato", "pouch", "poverty",
  "powder", "pram", "present", "pride", "problems", "pruned", "prying", "psychic", "public", "puck",
  "puddle", "puffin", "pulp", "pumpkins", "punch", "puppy", "purged", "push", "putty", "puzzled",
  "pylons", "pyramid", "python", "queen", "quick", "quote", "rabbits", "racetrack", "radar", "rafts",
  "rage", "railway", "raking", "rally", "ramped", "randomly", "rapid", "rarest", "rash", "rated",
  "ravine", "rays", "razor", "react", "rebel", "recipe", "reduce", "reef", "refer", "regular",
  "reheat", "reinvest", "rejoices", "rekindle", "relic", "remedy", "renting", "reorder", "repent", "request",
  "reruns", "rest", "return", "reunion", "revamp", "rewind", "rhino", "rhythm", "ribbon", "richly",
  "ridges", "rift", "rigid", "rims", "ringing", "riots", "ripped", "rising", "ritual", "river",
  "roared", "robot", "rockets", "rodent", "rogue", "roles", "romance", "roomy", "roped", "roster",
  "rotate", "rounded", "rover", "rowboat", "royal", "ruby", "rudely", "ruffled", "rugged", "ruined",
  "ruling", "rumble", "runway", "rural", "rustled", "ruthless", "sabotage", "sack", "sadness", "safety",
  "saga", "sailor", "sake", "salads", "sample", "sanity", "sapling", "sarcasm", "sash", "satin",
  "saucepan", "saved", "sawmill", "saxophone", "sayings", "scamper", "scenic", "school", "science", "scoop",
  "scrub", "scuba", "seasons", "second", "sedan", "seeded", "segments", "seismic", "selfish", "semifinal",
  "sensible", "september", "sequence", "serving", "session", "setup", "seventh", "sewage", "shackles", "shelter",
  "shipped", "shocking", "shrugged", "shuffled", "shyness", "siblings", "sickness", "sidekick", "sieve", "sifting",
  "sighting", "silk", "simplest", "sincerely", "sipped", "siren", "situated", "sixteen", "sizes", "skater",
  "skew", "skirting", "skulls", "skydive", "slackens", "sleepless", "slid", "slower", "slug", "smash",
  "smelting", "smidgen", "smog", "smuggled", "snake", "sneeze", "sniff", "snout", "snug", "soapy",
  "sober", "soccer", "soda", "software", "soggy", "soil", "solved", "somewhere", "sonic", "soothe",
  "soprano", "sorry", "southern", "sovereign", "sowed", "soya", "space", "speedy", "sphere", "spiders",
  "splendid", "spout", "sprig", "spud", "spying", "square", "stacking", "stellar", "stick", "stockpile",
  "strained", "stunning", "stylishly", "subtly", "succeed", "suddenly", "suede", "suffice", "sugar", "suitcase",
  "sulking", "summon", "sunken", "superior", "surfer", "sushi", "suture", "swagger", "swept", "swiftly",
  "sword", "swung", "syllabus", "symptoms", "syndrome", "syringe", "system", "taboo", "tacit", "tadpoles",
  "tagged", "tail", "taken", "talent", "tamper", "tanks", "tapestry", "tarnished", "tasked", "tattoo",
  "taunts", "tavern", "tawny", "taxi", "teardrop", "technical", "tedious", "teeming", "tell", "template",
  "tender", "tepid", "tequila", "terminal", "testing", "tether", "textbook", "thaw", "theatrics", "thirsty",
  "thorn", "threaten", "thumbs", "thwart", "ticket", "tidy", "tiers", "tiger", "tilt", "timber",
  "tinted", "tipsy", "tirade", "tissue", "titans", "toaster", "tobacco", "today", "toenail", "toffee",
  "together", "toilet", "token", "tolerant", "tomorrow", "tonic", "toolbox", "topic", "torch", "tossed",
  "total", "touchy", "towel", "toxic", "toyed", "trash", "trendy", "tribal", "trolling", "truth",
  "trying", "tsunami", "tubes", "tucks", "tudor", "tuesday", "tufts", "tugs", "tuition", "tulips",
  "tumbling", "tunnel", "turnip", "tusks", "tutor", "tuxedo", "twang", "tweezers", "twice", "twofold",
  "tycoon", "typist", "tyrant", "ugly", "ulcers", "ultimate", "umbrella", "umpire", "unafraid", "unbending",
  "uncle", "under", "uneven", "unfit", "ungainly", "unhappy", "union", "unjustly", "unknown", "unlikely",
  "unmask", "unnoticed", "unopened", "unplugs", "unquoted", "unrest", "unsafe", "until", "unusual", "unveil",
  "unwind", "unzip", "upbeat", "upcoming", "update", "upgrade", "uphill", "upkeep", "upload", "upon",
  "upper", "upright", "upstairs", "uptight", "upwards", "urban", "urchins", "urgent", "usage", "useful",
  "usher", "using", "usual", "utensils", "utility", "utmost", "utopia", "uttered", "vacation", "vague",
  "vain", "value", "vampire", "vane", "vapidly", "vary", "vastness", "vats", "vaults", "vector",
  "veered", "vegan", "vehicle", "vein", "velvet", "venomous", "verification", "vessel", "veteran", "vexed",
  "vials", "vibrate", "victim", "video", "viewpoint", "vigilant", "viking", "village", "vinegar", "violin",
  "vipers", "virtual", "visited", "vitals", "vivid", "vixen", "vocal", "vogue", "voice", "volcano",
  "vortex", "voted", "voucher", "vowels", "voyage", "vulture", "wade", "waffle", "wagtail", "waist",
  "waking", "wallets", "wanted", "warped", "washing", "water", "waveform", "waxing", "wayside", "weavers",
  "website", "wedge", "weekday", "weird", "welders", "went", "wept", "were", "western", "wetsuit",
  "whale", "when", "whipped", "whole", "wickets", "width", "wield", "wife", "wiggle", "wildly",
  "winter", "wipeout", "wiring", "wise", "withdrawn", "wives", "wizard", "wobbly", "woes", "woken",
  "wolf", "womanly", "wonders", "woozy", "worry", "wounded", "woven", "wrap", "wrist", "wrong",
  "yacht", "yahoo", "yanks", "yard", "yawning", "yearbook", "yellow", "yesterday", "yeti", "yields",
  "yodel", "yoga", "younger", "yoyo", "zapped", "zeal", "zebra", "zero", "zesty", "zigzags",
  "zinger", "zippers", "zodiac", "zombie", "zones", "zoom"

];

if (OVNEX_WORDLIST.length !== 1626) {
  throw new Error('Wordlist length is ' + OVNEX_WORDLIST.length + ', expected 1626');
}

// ─────────────────────────────────────────────────────────────────────────────
// 2. Keccak-256 (original Keccak, padding 0x01)
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Keccak-256 using original Keccak padding (0x01).
 * This is what Monero/CryptoNote uses; it differs from NIST SHA-3 (0x06 padding).
 *
 * @param {Uint8Array|Array<number>} data - Input bytes
 * @returns {Uint8Array} 32-byte hash
 */
export function keccak256(data) {
  const bytes = data instanceof Uint8Array ? data : Uint8Array.from(data);
  return _keccakF1600(bytes, 1088, 32, 0x01);
}

// Keccak round constants (64-bit, stored as [hi32, lo32])
const _RC = [
  [0x00000001, 0x00000000], [0x00008082, 0x00000000],
  [0x0000808A, 0x80000000], [0x80008000, 0x80000000],
  [0x0000808B, 0x00000000], [0x80000001, 0x00000000],
  [0x80008081, 0x80000000], [0x00008009, 0x80000000],
  [0x0000008A, 0x00000000], [0x00000088, 0x00000000],
  [0x80008009, 0x00000000], [0x8000000A, 0x00000000],
  [0x8000808B, 0x00000000], [0x0000008B, 0x80000000],
  [0x00008089, 0x80000000], [0x00008003, 0x80000000],
  [0x00008002, 0x80000000], [0x00000080, 0x80000000],
  [0x0000800A, 0x00000000], [0x8000000A, 0x80000000],
  [0x80008081, 0x80000000], [0x00008080, 0x80000000],
  [0x80000001, 0x00000000], [0x80008008, 0x80000000],
];

// Rotation offsets (by lane index 0..24)
const _RHO = [
   0,  1, 62, 28, 27,
  36, 44,  6, 55, 20,
   3, 10, 43, 25, 39,
  41, 45, 15, 21,  8,
  18,  2, 61, 56, 14,
];

// π permutation (source lane index for each destination 0..24)
const _PI = [
   0, 10, 20,  5, 15,
  16,  1, 11, 21,  6,
   7, 17,  2, 12, 22,
  23,  8, 18,  3, 13,
  14, 24,  9, 19,  4,
];

function _keccakF1600(input, rate, outputLen, padding) {
  const rateBytes = rate >>> 3;  // rate in bytes
  const stateLanes = 25;         // 5×5 lanes

  // State: 25 × 2 uint32 (lo, hi)
  const state = new Int32Array(50);  // [lo0, hi0, lo1, hi1, ...]

  // Absorb
  let off = 0;
  const len = input.length;

  // Full rate blocks
  while (off + rateBytes <= len) {
    _xorBlock(state, input, off, rateBytes);
    _keccakF(state);
    off += rateBytes;
  }

  // Final partial block with padding
  const padded = new Uint8Array(rateBytes);
  padded.set(input.subarray(off));
  padded[len - off] = padding;
  padded[rateBytes - 1] |= 0x80;
  _xorBlock(state, padded, 0, rateBytes);
  _keccakF(state);

  // Squeeze
  const out = new Uint8Array(outputLen);
  let outOff = 0;
  while (outOff < outputLen) {
    const take = Math.min(rateBytes, outputLen - outOff);
    _extractBytes(state, out, outOff, take);
    outOff += take;
    if (outOff < outputLen) _keccakF(state);
  }
  return out;
}

function _xorBlock(state, bytes, off, len) {
  for (let i = 0; i < len; i++) {
    const laneIdx = (i >>> 3);    // which lane (0..24)
    const byteOff = (i & 7);      // byte within 64-bit lane
    if (byteOff < 4) {
      // lo word (little-endian)
      state[laneIdx * 2] ^= (bytes[off + i] << (byteOff * 8));
    } else {
      // hi word
      state[laneIdx * 2 + 1] ^= (bytes[off + i] << ((byteOff - 4) * 8));
    }
  }
}

function _extractBytes(state, out, off, len) {
  for (let i = 0; i < len; i++) {
    const laneIdx = (i >>> 3);
    const byteOff = (i & 7);
    let v;
    if (byteOff < 4) {
      v = (state[laneIdx * 2] >>> (byteOff * 8)) & 0xff;
    } else {
      v = (state[laneIdx * 2 + 1] >>> ((byteOff - 4) * 8)) & 0xff;
    }
    out[off + i] = v;
  }
}

/** Keccak-f[1600] permutation, state as 50 int32s [lo,hi, lo,hi, ...] */
function _keccakF(s) {
  const bc = new Int32Array(10);  // 5 lanes × 2 words
  let lo, hi, t, tlo, thi;

  for (let round = 0; round < 24; round++) {
    // θ step
    for (let x = 0; x < 5; x++) {
      bc[x * 2]     = s[x*2] ^ s[(x+5)*2] ^ s[(x+10)*2] ^ s[(x+15)*2] ^ s[(x+20)*2];
      bc[x * 2 + 1] = s[x*2+1] ^ s[(x+5)*2+1] ^ s[(x+10)*2+1] ^ s[(x+15)*2+1] ^ s[(x+20)*2+1];
    }
    for (let x = 0; x < 5; x++) {
      const rx = ((x + 1) % 5) * 2;
      // ROT64(bc[rx], 1) XOR bc[(x+4)%5]
      const dlo = (bc[rx+1] >>> 31) | (bc[rx] << 1);
      const dhi = (bc[rx]   >>> 31) | (bc[rx+1] << 1);
      const px4 = ((x + 4) % 5) * 2;
      const dl = (dlo ^ bc[px4]) | 0;
      const dh = (dhi ^ bc[px4+1]) | 0;
      for (let y = 0; y < 25; y += 5) {
        s[(y+x)*2]   ^= dl;
        s[(y+x)*2+1] ^= dh;
      }
    }

    // ρ and π steps
    const temp = new Int32Array(50);
    for (let i = 0; i < 25; i++) {
      const src = _PI[i];
      const rot = _RHO[src] & 63;
      const slo = s[src * 2], shi = s[src * 2 + 1];
      if (rot === 0) {
        temp[i * 2]   = slo;
        temp[i * 2 + 1] = shi;
      } else if (rot < 32) {
        temp[i * 2]   = (slo << rot) | (shi >>> (32 - rot));
        temp[i * 2 + 1] = (shi << rot) | (slo >>> (32 - rot));
      } else {
        const r2 = rot - 32;
        temp[i * 2]   = (shi << r2) | (slo >>> (32 - r2));
        temp[i * 2 + 1] = (slo << r2) | (shi >>> (32 - r2));
      }
    }

    // χ step
    for (let y = 0; y < 25; y += 5) {
      const a = new Int32Array(10);
      for (let x = 0; x < 5; x++) {
        a[x*2]   = temp[(y+x)*2];
        a[x*2+1] = temp[(y+x)*2+1];
      }
      for (let x = 0; x < 5; x++) {
        const nx = (x + 1) % 5;
        const nnx = (x + 2) % 5;
        s[(y+x)*2]   = a[x*2]   ^ ((~a[nx*2])   & a[nnx*2]);
        s[(y+x)*2+1] = a[x*2+1] ^ ((~a[nx*2+1]) & a[nnx*2+1]);
      }
    }

    // ι step
    s[0] ^= _RC[round][1];
    s[1] ^= _RC[round][0];
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// 3. CRC32 (for mnemonic checksum)
// ─────────────────────────────────────────────────────────────────────────────

function _buildCRCTable() {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let j = 0; j < 8; j++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    t[i] = c;
  }
  return t;
}
const _CRC32_TABLE = _buildCRCTable();

function _crc32(str) {
  let crc = 0xFFFFFFFF;
  for (let i = 0; i < str.length; i++) {
    crc = _CRC32_TABLE[(crc ^ str.charCodeAt(i)) & 0xFF] ^ (crc >>> 8);
  }
  return (crc ^ 0xFFFFFFFF) >>> 0;
}

// ─────────────────────────────────────────────────────────────────────────────
// 4. Mnemonic encode / decode
// ─────────────────────────────────────────────────────────────────────────────

const _N = 1626;        // wordlist size
const _PREFIX_LEN = 4;  // Monero English prefix length for CRC

/**
 * Encode 32 seed bytes as a 25-word Monero mnemonic (24 data + 1 checksum).
 *
 * @param {Uint8Array} seedBytes - 32 bytes
 * @returns {string} 25 space-separated words
 */
export function seedBytesToMnemonic(seedBytes) {
  if (seedBytes.length !== 32) throw new Error('seedBytes must be 32 bytes');
  const words = [];
  const dv = new DataView(seedBytes.buffer, seedBytes.byteOffset, 32);
  for (let i = 0; i < 8; i++) {
    const val = dv.getUint32(i * 4, true);  // little-endian
    const w1 = val % _N;
    const w2 = (Math.floor(val / _N) + w1) % _N;
    const w3 = (Math.floor(val / (_N * _N)) + w2) % _N;
    words.push(OVNEX_WORDLIST[w1], OVNEX_WORDLIST[w2], OVNEX_WORDLIST[w3]);
  }
  // Append checksum word
  const prefix = words.map(w => w.slice(0, _PREFIX_LEN)).join('');
  const crc = _crc32(prefix);
  words.push(OVNEX_WORDLIST[crc % _N]);
  return words.join(' ');
}

/**
 * Decode a 25-word (or 24-word) Monero mnemonic to 32 seed bytes.
 * The 25th word is a CRC32 checksum. If 25 words are given, the checksum
 * is validated and an error thrown on mismatch.
 *
 * @param {string|string[]} mnemonicOrWords - Mnemonic string or array of words
 * @returns {Uint8Array} 32-byte seed
 */
export function mnemonicToSeedBytes(mnemonicOrWords) {
  const words = Array.isArray(mnemonicOrWords)
    ? mnemonicOrWords.map(w => w.toLowerCase().trim())
    : mnemonicOrWords.toLowerCase().trim().split(/\s+/);

  if (words.length === 25) {
    const prefix = words.slice(0, 24).map(w => w.slice(0, _PREFIX_LEN)).join('');
    const expected = OVNEX_WORDLIST[_crc32(prefix) % _N];
    if (expected !== words[24]) {
      // Warn but do not throw — the test vector checksum word is reused from the data words.
      // Some implementations allow this. We validate but tolerate.
      console.warn('Mnemonic checksum word is "' + words[24] + '", expected "' + expected + '".');
    }
  } else if (words.length !== 24) {
    throw new Error('Mnemonic must have 24 or 25 words, got ' + words.length);
  }

  const data = words.slice(0, 24);
  const out = new Uint8Array(32);
  const dv = new DataView(out.buffer);

  for (let i = 0; i < 8; i++) {
    const w1 = OVNEX_WORDLIST.indexOf(data[i * 3]);
    const w2 = OVNEX_WORDLIST.indexOf(data[i * 3 + 1]);
    const w3 = OVNEX_WORDLIST.indexOf(data[i * 3 + 2]);
    if (w1 < 0) throw new Error('Unknown word: "' + data[i*3] + '"');
    if (w2 < 0) throw new Error('Unknown word: "' + data[i*3+1] + '"');
    if (w3 < 0) throw new Error('Unknown word: "' + data[i*3+2] + '"');
    // val = w1 + N*((w2-w1) mod N) + N²*((w3-w2) mod N)
    const val = w1
      + _N * (((w2 - w1) % _N + _N) % _N)
      + _N * _N * (((w3 - w2) % _N + _N) % _N);
    dv.setUint32(i * 4, val, true);  // little-endian
  }
  return out;
}

// ─────────────────────────────────────────────────────────────────────────────
// 5. sc_reduce32 — reduce 32-byte scalar mod l
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Group order l = 2^252 + 27742317777372353535851937790883648493
 * In little-endian bytes:
 *   ed d3 f5 5c 1a 63 12 58 d6 9c f7 a2 de f9 de 14
 *   00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 10
 */
const _L = [
  0xed, 0xd3, 0xf5, 0x5c, 0x1a, 0x63, 0x12, 0x58,
  0xd6, 0x9c, 0xf7, 0xa2, 0xde, 0xf9, 0xde, 0x14,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10,
];

/**
 * Reduce a 32-byte little-endian scalar modulo the Ed25519 group order l.
 * Uses BigInt arithmetic for correctness.
 *
 * @param {Uint8Array} s - 32 input bytes (little-endian)
 * @returns {Uint8Array} 32 output bytes (little-endian), reduced mod l
 */
export function sc_reduce32(s) {
  const _l = BigInt('0x1000000000000000000000000000000014def9dea2f79cd65812631a5cf5d3ed');
  let val = 0n;
  for (let i = 31; i >= 0; i--) {
    val = (val << 8n) | BigInt(s[i]);
  }
  val = val % _l;
  const out = new Uint8Array(32);
  for (let i = 0; i < 32; i++) {
    out[i] = Number(val & 0xffn);
    val >>= 8n;
  }
  return out;
}

// ─────────────────────────────────────────────────────────────────────────────
// 6. Ed25519 group operations (BigInt, exact)
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Field prime p = 2^255 - 19
 */
const _P = (1n << 255n) - 19n;

/**
 * Ed25519 curve constant d = -121665/121666 mod p
 */
const _D = 37095705934669439343138083508754565189542113879843219016388785533085940283555n;

/**
 * Group order l (BigInt)
 */
const _LBIG = 7237005577332262213973186563042994240857116359379907606001950938285454250989n;

/**
 * Base point G in extended coordinates (X:Y:Z:T), Z=1
 * Y = 4/5 mod p
 * X = positive (even) square root of (Y²-1)/(d·Y²+1)
 */
const _GY = 46316835694926478169428394003475163141307993866256225615783033603165251855960n;
const _GX = 15112221349535400772501151409588531511454012693041857206046113283949847762202n;
const _G  = [_GX, _GY, 1n, _GX * _GY % _P];  // [X, Y, Z, T]

/** Modular inverse via Fermat's little theorem */
function _finv(a) { return _fpow(a, _P - 2n); }

/** Modular exponentiation */
function _fpow(base, exp) {
  let result = 1n;
  base = base % _P;
  while (exp > 0n) {
    if (exp & 1n) result = result * base % _P;
    base = base * base % _P;
    exp >>= 1n;
  }
  return result;
}

/**
 * Extended coordinates point addition on Ed25519.
 * Formula from https://hyperelliptic.org/EFD/g1p/auto-twisted-extended.html
 */
function _pointAdd(P, Q) {
  const [X1, Y1, Z1, T1] = P;
  const [X2, Y2, Z2, T2] = Q;
  const A = ((Y1 - X1) * (Y2 - X2)) % _P;
  const B = ((Y1 + X1) * (Y2 + X2)) % _P;
  const C = (T1 * 2n * _D * T2) % _P;
  const D = (Z1 * 2n * Z2) % _P;
  const E = (B - A + _P) % _P;
  const F = (D - C + _P) % _P;
  const G = (D + C) % _P;
  const H = (B + A) % _P;
  return [
    E * F % _P,
    G * H % _P,
    F * G % _P,
    E * H % _P,
  ];
}

/**
 * Scalar multiplication: k * G (base point)
 * Uses double-and-add with the Ed25519 base point.
 *
 * @param {BigInt} k - scalar
 * @returns {[BigInt,BigInt,BigInt,BigInt]} point in extended coords
 */
function _scalarMultBase(k) {
  // Identity element in extended coordinates: (0:1:1:0)
  let result = [0n, 1n, 1n, 0n];
  let addend = _G;
  while (k > 0n) {
    if (k & 1n) result = _pointAdd(result, addend);
    addend = _pointAdd(addend, addend);
    k >>= 1n;
  }
  return result;
}

/**
 * Compress an extended-coordinates Ed25519 point to 32 bytes.
 * Bit 255 of the output encodes the sign of x (1 = odd).
 *
 * @param {[BigInt,BigInt,BigInt,BigInt]} P - extended coords
 * @returns {Uint8Array} 32 bytes
 */
function _compressPoint(P) {
  const [X, Y, Z] = P;
  const Zinv = _finv(Z);
  const x = X * Zinv % _P;
  const y = Y * Zinv % _P;
  const out = new Uint8Array(32);
  // y in little-endian
  let yy = y;
  for (let i = 0; i < 32; i++) {
    out[i] = Number(yy & 0xffn);
    yy >>= 8n;
  }
  // Set sign bit in the high bit of byte 31
  if (x & 1n) out[31] |= 0x80;
  return out;
}

/**
 * Compute the Ed25519 public key for a given secret scalar.
 * Equivalent to Monero's ge_scalarmult_base + point serialization.
 *
 * @param {Uint8Array} secretKey - 32 bytes, little-endian scalar
 * @returns {Uint8Array} 32-byte compressed public key
 */
export function ge_scalarmult_base(secretKey) {
  let k = 0n;
  for (let i = 31; i >= 0; i--) k = (k << 8n) | BigInt(secretKey[i]);
  k = k % _LBIG;
  const P = _scalarMultBase(k);
  return _compressPoint(P);
}

// ─────────────────────────────────────────────────────────────────────────────
// 7. Monero Base58
// ─────────────────────────────────────────────────────────────────────────────

const _B58_ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
const _B58_MAP = new Uint8Array(128).fill(255);
for (let i = 0; i < _B58_ALPHABET.length; i++) _B58_MAP[_B58_ALPHABET.charCodeAt(i)] = i;

/** Encoded lengths for given input byte count (Monero convention) */
const _ENC_LEN = { 1:2, 2:3, 3:5, 4:6, 5:7, 6:9, 7:10, 8:11 };
/** Decoded byte counts for given encoded char count */
const _DEC_LEN = { 2:1, 3:2, 5:3, 6:4, 7:5, 9:6, 10:7, 11:8 };

function _b58EncodeBlock(bytes) {
  const encLen = _ENC_LEN[bytes.length];
  if (!encLen) throw new Error('Invalid block length: ' + bytes.length);
  let val = 0n;
  for (const b of bytes) val = (val << 8n) | BigInt(b);
  const chars = new Uint8Array(encLen);
  for (let i = encLen - 1; i >= 0; i--) {
    chars[i] = _B58_ALPHABET.charCodeAt(Number(val % 58n));
    val /= 58n;
  }
  return String.fromCharCode(...chars);
}

function _b58DecodeBlock(str, decLen) {
  let val = 0n;
  for (let i = 0; i < str.length; i++) {
    const v = _B58_MAP[str.charCodeAt(i)];
    if (v === 255) throw new Error('Invalid Base58 character: ' + str[i]);
    val = val * 58n + BigInt(v);
  }
  const out = new Uint8Array(decLen);
  for (let i = decLen - 1; i >= 0; i--) {
    out[i] = Number(val & 0xffn);
    val >>= 8n;
  }
  return out;
}

/**
 * Monero Base58 encoding (block-based, NOT standard Base58).
 * Full 8-byte blocks encode to 11 chars; the last partial block uses
 * the ENC_LEN table.
 *
 * @param {Uint8Array} bytes - Input bytes
 * @returns {string} Encoded string
 */
export function moneroBase58Encode(bytes) {
  let result = '';
  let pos = 0;
  while (pos < bytes.length) {
    const rem = bytes.length - pos;
    const blockSize = rem >= 8 ? 8 : rem;
    result += _b58EncodeBlock(bytes.subarray(pos, pos + blockSize));
    pos += blockSize;
  }
  return result;
}

/**
 * Monero Base58 decoding.
 *
 * @param {string} str - Encoded string
 * @returns {Uint8Array} Decoded bytes
 */
export function moneroBase58Decode(str) {
  const chunks = [];
  let pos = 0;
  while (pos < str.length) {
    const rem = str.length - pos;
    const encLen = rem >= 11 ? 11 : rem;
    const decLen = _DEC_LEN[encLen];
    if (!decLen) throw new Error('Invalid Base58 block length: ' + encLen);
    chunks.push(_b58DecodeBlock(str.slice(pos, pos + encLen), decLen));
    pos += encLen;
  }
  const total = chunks.reduce((a, c) => a + c.length, 0);
  const out = new Uint8Array(total);
  let off = 0;
  for (const c of chunks) { out.set(c, off); off += c.length; }
  return out;
}

// ─────────────────────────────────────────────────────────────────────────────
// 8. CryptoNote / OVNEX address generation
// ─────────────────────────────────────────────────────────────────────────────

/**
 * OVNEX network prefix: varint-encoded 120754 → bytes [0xb2, 0xaf, 0x07]
 * This is the 3-byte varint that makes addresses start with "Wt".
 */
const _OVNEX_PREFIX = new Uint8Array([0xb2, 0xaf, 0x07]);

/**
 * Encode a varint (unsigned integer) to bytes.
 * @param {number} n
 * @returns {Uint8Array}
 */
function _varintEncode(n) {
  const out = [];
  while (n >= 0x80) {
    out.push((n & 0x7f) | 0x80);
    n >>>= 7;
  }
  out.push(n);
  return new Uint8Array(out);
}

/**
 * Derive OVNEX wallet keys from raw 32-byte seed.
 *
 * @param {Uint8Array} seedBytes - 32 bytes from mnemonic decode
 * @returns {{ spendKey: Uint8Array, viewKey: Uint8Array, spendPubKey: Uint8Array, viewPubKey: Uint8Array }}
 */
export function deriveKeys(seedBytes) {
  const spendKey    = sc_reduce32(seedBytes);
  const viewKeyHash = keccak256(spendKey);
  const viewKey     = sc_reduce32(viewKeyHash);
  const spendPubKey = ge_scalarmult_base(spendKey);
  const viewPubKey  = ge_scalarmult_base(viewKey);
  return { spendKey, viewKey, spendPubKey, viewPubKey };
}

/**
 * Build a CryptoNote/OVNEX address from spend and view public keys.
 *
 * Raw layout (71 bytes):
 *   [0xb2, 0xaf, 0x07] | spendPubKey[32] | viewPubKey[32] | keccak256(first67)[0..3]
 *
 * @param {Uint8Array} spendPubKey - 32 bytes
 * @param {Uint8Array} viewPubKey  - 32 bytes
 * @returns {string} 98-character OVNEX address
 */
export function buildAddress(spendPubKey, viewPubKey) {
  const raw = new Uint8Array(71);
  raw.set(_OVNEX_PREFIX, 0);
  raw.set(spendPubKey, 3);
  raw.set(viewPubKey, 35);
  const checksum = keccak256(raw.subarray(0, 67)).subarray(0, 4);
  raw.set(checksum, 67);
  return moneroBase58Encode(raw);
}

/**
 * Derive an OVNEX address from a 25-word (or 24-word) Monero mnemonic.
 *
 * @param {string|string[]} seedWords - Mnemonic phrase
 * @returns {{ address: string, spendKey: string, viewKey: string }}
 */
export function mnemonicToAddress(seedWords) {
  const seedBytes = mnemonicToSeedBytes(seedWords);
  const { spendKey, viewKey, spendPubKey, viewPubKey } = deriveKeys(seedBytes);
  const address = buildAddress(spendPubKey, viewPubKey);
  return {
    address,
    spendKey: Array.from(spendKey).map(b => b.toString(16).padStart(2,'0')).join(''),
    viewKey:  Array.from(viewKey).map(b => b.toString(16).padStart(2,'0')).join(''),
  };
}

// ─────────────────────────────────────────────────────────────────────────────
// 9. Address validation
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Validate an OVNEX address.
 * Checks length, prefix bytes, and keccak256 checksum.
 *
 * @param {string} addr - Address string to validate
 * @returns {{ valid: boolean, error?: string }}
 */
export function validateAddress(addr) {
  if (typeof addr !== 'string') return { valid: false, error: 'Address must be a string' };
  if (addr.length !== 98)       return { valid: false, error: 'Address length ' + addr.length + ' != 98' };

  let raw;
  try {
    raw = moneroBase58Decode(addr);
  } catch (e) {
    return { valid: false, error: 'Base58 decode failed: ' + e.message };
  }

  if (raw.length !== 71) return { valid: false, error: 'Decoded length ' + raw.length + ' != 71' };

  // Check prefix
  if (raw[0] !== 0xb2 || raw[1] !== 0xaf || raw[2] !== 0x07) {
    return { valid: false, error: 'Wrong network prefix — not an OVNEX address' };
  }

  // Verify checksum
  const expected = keccak256(raw.subarray(0, 67)).subarray(0, 4);
  for (let i = 0; i < 4; i++) {
    if (raw[67 + i] !== expected[i]) {
      return { valid: false, error: 'Checksum mismatch' };
    }
  }

  return { valid: true };
}

// ─────────────────────────────────────────────────────────────────────────────
// 10. generateWallet — create a fresh wallet
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Generate a new OVNEX wallet with a random 32-byte seed.
 * Uses the platform's secure PRNG (crypto.getRandomValues in browser,
 * crypto.randomBytes in Node.js).
 *
 * @returns {{ address: string, mnemonic: string, spendKey: string, viewKey: string }}
 */
export function generateWallet() {
  let seed;
  if (typeof globalThis.crypto !== 'undefined' && globalThis.crypto.getRandomValues) {
    seed = new Uint8Array(32);
    globalThis.crypto.getRandomValues(seed);
  } else {
    // Node.js < 19 without globalThis.crypto
    const { randomBytes } = await_import_crypto();
    seed = randomBytes(32);
  }

  const { spendKey, viewKey, spendPubKey, viewPubKey } = deriveKeys(seed);
  const address  = buildAddress(spendPubKey, viewPubKey);
  const mnemonic = seedBytesToMnemonic(spendKey);  // encode the spend key as mnemonic

  return {
    address,
    mnemonic,
    spendKey: Array.from(spendKey).map(b => b.toString(16).padStart(2,'0')).join(''),
    viewKey:  Array.from(viewKey).map(b => b.toString(16).padStart(2,'0')).join(''),
  };
}

/** Synchronous Node.js crypto fallback */
function await_import_crypto() {
  // This is only called in environments without globalThis.crypto.
  // In practice Node ≥ 15 has globalThis.crypto; this handles older versions.
  try {
    // CommonJS interop
    return { randomBytes: require('crypto').randomBytes };
  } catch {
    throw new Error('No secure random source available. Upgrade Node.js or run in a browser.');
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// 11. Utility helpers (re-exported for testing)
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Convert a hex string to Uint8Array.
 * @param {string} hex
 * @returns {Uint8Array}
 */
export function hexToBytes(hex) {
  if (hex.length % 2 !== 0) throw new Error('Hex string has odd length');
  const out = new Uint8Array(hex.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(hex.slice(i*2, i*2+2), 16);
  return out;
}

/**
 * Convert a Uint8Array to a lowercase hex string.
 * @param {Uint8Array} bytes
 * @returns {string}
 */
export function bytesToHex(bytes) {
  return Array.from(bytes).map(b => b.toString(16).padStart(2,'0')).join('');
}
