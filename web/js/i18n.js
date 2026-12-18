// English and Tamil interface strings. The Tamil lines are drafts and need a native speaker's
// check before the pilot: each one is marked TODO(ta-review).
//
// Use t("key") in JS, or data-i18n="key" on an element (data-i18n-attr="aria-label" to set an
// attribute instead of the text). setLang() switches <html lang> so screen readers and fonts follow.

const STRINGS = {
  en: {
    "nav.home": "Home",
    "nav.ride": "Ride",
    "nav.map": "Hazard map",
    "nav.replay": "Replay",
    "nav.skip": "Skip to content",
    "lang.label": "Language",
    "update.available": "Update available",
    "update.reload": "Reload",
    "synthetic.tag": "SYNTHETIC",
    "synthetic.home": "{n} of {total} rides are made-up demo data (bumpahead seed-demo), not field data.",
    "synthetic.map": "These rides are made-up demo data (bumpahead seed-demo), not field data.",
    "synthetic.replay": "This ride is made-up demo data, not a real ride.",
    "live.tag": "LIVE",
    "live.note": "Figures from the rides in this server's database.",
    "err.server": "The server is not reachable. Start it with: bumpahead demo",
    "danger.1": "Low",
    "danger.2": "Guarded",
    "danger.3": "Elevated",
    "danger.4": "High",
    "danger.5": "Severe",
    "status.candidate": "Candidate",
    "status.confirmed": "Confirmed",
    "status.retired": "Retired",
    "type.pothole": "Pothole",
    "type.speed_breaker": "Speed breaker",
    "type.crack": "Crack / rough road",
    "type.other": "Other hazard",
    "map.filter.crash": "Near recorded crashes only",
    "drawer.type": "Type",
    "drawer.crash": "Recorded crash cluster",
    "drawer.crash.m": "{m} m away",
    "city.title": "Send to the city",
    "city.note": "You send it yourself. Nothing is posted automatically.",
    "city.nonumber": "No city WhatsApp number is set, so WhatsApp asks who to send it to.",
    "city.whatsapp": "WhatsApp",
    "city.x": "Post on X",
    "city.copy": "Copy text",
    "city.share": "Share",
    "city.copied": "Copied.",
    "city.msg": "{type} on the road, danger {danger}/100 for two-wheeler riders. Location {lat}, {lon}: {osm} . First seen {date}. Reported via BumpAhead.",
    "city.photo": "Photo: {url}",
    "replay.feed.heard": "pillion marked HEARD",

    // Homepage
    "home.eyebrow": "Theme 02 · Protecting two-wheeler riders",
    "home.title": "Hear the pothole before you hit it.",
    "home.lead": "Riders' phones feel potholes, warn the riders behind, and feed the city's existing systems. The hazard map is an open feed, designed to plug into the tools the city already uses.",
    "home.cta.replay": "Hear a replay",
    "home.cta.map": "Open the hazard map",
    "home.cta.ride": "Start a ride",
    "home.hint": "Replay runs on a laptop with sound. Riding needs a phone on a handlebar mount over HTTPS.",
    "home.card.example": "How a warning looks on the rider's phone",
    "home.card.timing": "At 40 km/h the warning comes {m} m (about {s} s) before the pothole",
    "home.stats.title": "Live from this server",
    "home.stats.rides": "rides recorded",
    "home.stats.km": "km ridden",
    "home.stats.bumps": "jolts felt",
    "home.stats.confirmed": "confirmed hazards",
    "home.stats.retired": "retired as repaired",
    "home.stats.warn": "voice warnings given",
    "home.how.title": "How it works",
    "home.how.sub": "The phone's motion sensor does the finding, so it works at night and when rain hides a pothole. Every step is a simple, documented rule.",
    "home.how.1.t": "Feel",
    "home.how.1.d": "A sharp vertical jolt is tagged with GPS position, speed and heading. Any mount angle works.",
    "home.how.2.t": "Confirm",
    "home.how.2.d": "A hazard is confirmed when two separate rides hit it. Clean passes later retire it as repaired.",
    "home.how.3.t": "Warn",
    "home.how.3.d": "Riders behind hear a short warning early enough to brake, only for hazards on their side of the road.",
    "home.roles.title": "Pick your role",
    "home.role.ride.k": "Rider · phone",
    "home.role.ride.d": "Senses jolts and plays warnings. Set up once, then never touch the phone while moving.",
    "home.role.map.k": "City · laptop",
    "home.role.map.d": "Every hazard with its evidence and \"why this score\", plus the fix-first list.",
    "home.role.replay.k": "Judges · laptop",
    "home.role.replay.d": "Play a recorded ride and hear the real warnings. No phone and no riding needed.",
    "home.fix.title": "Fix first",
    "home.fix.sub": "The most dangerous hazards for two-wheelers right now.",
    "home.fix.none": "No hazards yet. Record rides, or run bumpahead seed-demo.",
    "home.footer.event": "Road Safety Hackathon 2027 · CoERS, IIT Madras",
    "home.footer.source": "Source code (GitHub link added at submission)",

    // Ride screen
    "ride.title": "Ride",
    "ride.intro": "Set everything here before you ride. Never touch the phone while moving.",
    "ride.check.title": "Before you ride",
    "ride.check.mount": "Phone is firmly mounted (handlebar, or dashboard in a car)",
    "ride.check.volume": "Volume is up (or earphone in)",
    "ride.check.helmet": "Helmet on (two-wheeler). Pillion or passenger knows the three marker buttons",
    "ride.check.secure": "Secure connection (HTTPS)",
    "ride.check.motion": "Motion sensor available",
    "ride.check.online": "Online (rides still record offline)",
    "ride.check.test": "Test voice",
    "ride.mode": "Mode",
    "ride.vehicle": "Vehicle",
    "ride.vehicle.two_wheeler": "Two-wheeler",
    "ride.vehicle.car": "Car (test only: results kept apart as a car proxy)",
    "ride.vehicle.bicycle": "Bicycle",
    "ride.mode.ride": "Ride: sense and warn",
    "ride.mode.collect": "Collect: sense only (data rides)",
    "ride.mode.control": "Control: warnings logged, not played (A/B test)",
    "ride.voice": "Voice",
    "ride.conditions": "Conditions",
    "ride.raining": "Raining now",
    "ride.camera": "Record video (collect mode, rear camera)",
    "ride.start": "Start ride",
    "ride.start.blocked": "Tick the three checks above and choose the vehicle to start.",
    "ride.pending": "{n} items from earlier rides waiting to send.",
    "ride.status.safe": "Riding safely",
    "ride.status.collect": "Collecting",
    "ride.status.control": "Riding (control ride)",
    "ride.status.nogps": "Waiting for GPS",
    "ride.status.offline": "Offline: saving on the phone",
    "ride.mark": "MARK",
    "ride.mark.hint": "Pillion or passenger: tap at each hazard",
    "ride.stat.gps": "GPS ±",
    "ride.stat.speed": "km/h",
    "ride.stat.bumps": "Bumps",
    "ride.stat.marks": "Marks",
    "ride.stat.warn": "Warnings",
    "ride.stat.queue": "To send",
    "ride.stop": "Stop",
    "ride.stop.confirm": "Tap again to stop",
    "ride.done.title": "Ride saved",
    "ride.done.duration": "Time",
    "ride.done.km": "Distance",
    "ride.done.sent": "Everything sent.",
    "ride.done.waiting": "{n} uploads waiting for network. They send by themselves later.",
    "ride.done.send": "Send now",
    "ride.done.download": "Download ride data",
    "ride.done.video": "Download video",
    "ride.done.new": "New ride",
    "ride.err.https": "This page must be opened over HTTPS. See docs/phone-testing.md.",
    "ride.err.motion": "The motion sensor was refused. Allow motion access in the browser settings and try again.",
    "ride.err.gps": "Location was refused. Allow location for this site and try again.",
    "ride.err.config": "Cannot reach the server and no saved settings yet. Connect once, then rides work offline.",
    "ride.err.generic": "Could not start: {msg}",
    "consent.title": "Choose what this phone shares",
    "consent.intro": "BumpAhead never asks for a name, phone number or account. This phone gets a random id that only it knows.",
    "consent.rider.title": "Rider",
    "consent.rider.body": "Sends only jolts with their place, hazards you passed without a jolt, and warnings. No route, no raw motion, no video.",
    "consent.trial.title": "Field-trial participant (test rides)",
    "consent.trial.body": "Also sends your route (one point a second, first and last 200 m removed), raw motion and, if you switch it on, video. Used only to test BumpAhead. Choose this only if you joined a test ride.",
    "consent.keep": "Raw routes, motion and video are deleted after {days} days. Hazards stay. You can delete everything this phone sent at any time from the Ride page.",
    "consent.continue": "Continue",
    "consent.version": "Consent text version {v}. A design note, not legal advice.",
    "ride.level.label": "Data shared",
    "ride.level.rider": "Rider: jolts, clean passes and warnings only",
    "ride.level.trial": "Field trial: also route, raw motion and video",
    "ride.level.change": "Change",
    "ride.collect.trial": "Collect mode and video need the field-trial level.",
    "ride.delete": "Delete my data",
    "ride.delete.confirm": "Delete every ride this phone sent to the server? This cannot be undone.",
    "ride.delete.done": "Deleted {n} rides from the server.",
    "ride.delete.fail": "Could not delete now ({msg}). Try again when online.",
    "ride.mark.pothole": "POTHOLE",
    "ride.mark.breaker": "SPEED BREAKER",
    "ride.mark.other": "OTHER",
    "ride.mark.other.hint": "Manhole, joint, rough patch",
    "ride.heard": "HEARD",
    "ride.heard.hint": "Pillion or passenger: tap if the rider or driver heard the warning",

    // Warnings (banner and full-screen flash)
    "warn.pothole": "Pothole ahead",
    "warn.speedbreaker": "Speed breaker ahead",
    "warn.rough": "Rough road ahead",
    "warn.left": "left",
    "warn.centre": "centre",
    "warn.right": "right",

    // Map page
    "map.title": "Hazard map and fix-first list",
    "map.filter.status": "Status",
    "map.filter.all": "All active",
    "map.filter.minDanger": "Minimum danger",
    "map.filter.retired": "Show retired (likely repaired)",
    "map.legend": "Legend",
    "map.legend.candidate": "Candidate: one rider so far, no warnings",
    "map.legend.retired": "Retired: clean passes since, likely repaired",
    "map.list.title": "Fix-first list",
    "map.list.note": "Most dangerous to two-wheeler riders first. Danger is a transparent heuristic: jolt severity × riders hit × night or rain. It is not a validated crash model.",
    "map.list.count": "{n} hazards shown",
    "map.csv": "Download CSV",
    "map.print": "Print",
    "map.none": "No hazards match. Record rides, or run bumpahead seed-demo.",
    "map.col.rank": "#",
    "map.col.hazard": "Hazard",
    "map.col.danger": "Danger",
    "map.col.riders": "Riders hit",
    "map.col.status": "Status",
    "drawer.close": "Close details",
    "drawer.why": "Why this score",
    "drawer.severity": "Severity",
    "drawer.exposure": "Riders",
    "drawer.condition": "Night / rain",
    "drawer.formula": "danger = 100 × severity × riders × conditions",
    "drawer.riders": "Riders hit",
    "drawer.jolts": "{n} jolts",
    "drawer.passes": "Clean passes",
    "drawer.confidence": "Confidence",
    "drawer.nightwet": "Night / rain hits",
    "drawer.first": "First seen",
    "drawer.last": "Last seen",
    "drawer.heading": "Direction of travel",
    "drawer.camera": "Camera check",
    "drawer.camera.none": "Not camera-checked",
    "drawer.osm": "Open in OpenStreetMap",

    // Replay page
    "replay.title": "Replay a recorded ride",
    "replay.intro": "Plays a recorded GPS track through the same warning code the phone runs, with the same voice clips. Turn your sound on.",
    "replay.ride": "Ride",
    "replay.play": "Play",
    "replay.pause": "Pause",
    "replay.reset": "Restart",
    "replay.speed": "Speed",
    "replay.voice": "Voice",
    "replay.timeline": "Ride timeline",
    "replay.ready": "Ready",
    "replay.end": "End of ride",
    "replay.riding": "Riding",
    "replay.notrack": "This ride has no GPS track",
    "replay.norides": "No recorded rides yet. Run bumpahead seed-demo.",
    "replay.hud.speed": "Speed",
    "replay.hud.dwarn": "Warns at",
    "replay.hud.next": "Next hazard",
    "replay.hud.time": "Ride time",
    "replay.feed": "Warnings",
    "replay.feed.row": "{text} · {m} m before at {v} km/h (about {s} s)",
    "replay.note": "Replay uses today's hazard map. The circle shows the warning distance at the current speed. Voice plays at 1× and 4×; at 8× only the banner shows.",
    "replay.compare.title": "Compare: do warned riders slow down?",
    "replay.compare.sub": "Mean speed approaching confirmed hazards, warned rides against control rides (warnings logged, not played).",
    "replay.compare.x": "metres before the hazard",
    "replay.compare.y": "km/h",
    "replay.compare.ride": "Warned (ride)",
    "replay.compare.control": "Not warned (control)",
    "replay.compare.none": "Needs at least one ride and one control ride on the same hazards.",
  },
  ta: {
    "nav.home": "முகப்பு", // TODO(ta-review)
    "nav.ride": "பயணம்", // TODO(ta-review)
    "nav.map": "ஆபத்து வரைபடம்", // TODO(ta-review)
    "nav.replay": "மறு இயக்கம்", // TODO(ta-review)
    "nav.skip": "உள்ளடக்கத்திற்குச் செல்", // TODO(ta-review)
    "lang.label": "மொழி", // TODO(ta-review)
    "update.available": "புதிய பதிப்பு உள்ளது", // TODO(ta-review)
    "update.reload": "மீண்டும் ஏற்று", // TODO(ta-review)
    "synthetic.tag": "SYNTHETIC",
    "synthetic.home": "{total} பயணங்களில் {n} செயற்கை மாதிரித் தரவு (bumpahead seed-demo), களத் தரவு அல்ல.", // TODO(ta-review)
    "synthetic.map": "இந்தப் பயணங்கள் செயற்கை மாதிரித் தரவு, களத் தரவு அல்ல.", // TODO(ta-review)
    "synthetic.replay": "இந்தப் பயணம் செயற்கை மாதிரித் தரவு, உண்மையான பயணம் அல்ல.", // TODO(ta-review)
    "live.tag": "LIVE",
    "live.note": "இந்தச் சர்வரில் உள்ள பயணங்களின் எண்ணிக்கைகள்.", // TODO(ta-review)
    "err.server": "சர்வரை அணுக முடியவில்லை. இயக்க: bumpahead demo", // TODO(ta-review)
    "danger.1": "குறைவு", // TODO(ta-review)
    "danger.2": "கவனம்", // TODO(ta-review)
    "danger.3": "மிதமானது", // TODO(ta-review)
    "danger.4": "அதிகம்", // TODO(ta-review)
    "danger.5": "மிக அதிகம்", // TODO(ta-review)
    "status.candidate": "சாத்தியம்", // TODO(ta-review)
    "status.confirmed": "உறுதி", // TODO(ta-review)
    "status.retired": "சரிசெய்யப்பட்டது", // TODO(ta-review)
    "type.pothole": "குழி", // TODO(ta-review)
    "type.speed_breaker": "வேகத்தடை", // TODO(ta-review)
    "type.crack": "விரிசல் / மோசமான சாலை", // TODO(ta-review)
    "type.other": "மற்ற ஆபத்து", // TODO(ta-review)
    "map.filter.crash": "பதிவான விபத்துகளுக்கு அருகில் உள்ளவை மட்டும்", // TODO(ta-review)
    "drawer.type": "வகை", // TODO(ta-review)
    "drawer.crash": "பதிவான விபத்துக் கொத்து", // TODO(ta-review)
    "drawer.crash.m": "{m} மீ தொலைவில்", // TODO(ta-review)
    "city.title": "மாநகராட்சிக்கு அனுப்பு", // TODO(ta-review)
    "city.note": "நீங்களே அனுப்புகிறீர்கள். எதுவும் தானாக வெளியிடப்படாது.", // TODO(ta-review)
    "city.nonumber": "மாநகராட்சி WhatsApp எண் அமைக்கப்படவில்லை, எனவே யாருக்கு அனுப்புவது என்று WhatsApp கேட்கும்.", // TODO(ta-review)
    "city.whatsapp": "WhatsApp", // TODO(ta-review)
    "city.x": "X-இல் பதிவிடு", // TODO(ta-review)
    "city.copy": "உரையை நகலெடு", // TODO(ta-review)
    "city.share": "பகிர்", // TODO(ta-review)
    "city.copied": "நகலெடுக்கப்பட்டது.", // TODO(ta-review)
    "city.msg": "சாலையில் {type}, இருசக்கர வாகன ஓட்டிகளுக்கு ஆபத்து {danger}/100. இடம் {lat}, {lon}: {osm} . முதலில் கண்டது {date}. BumpAhead மூலம் தெரிவிக்கப்பட்டது.", // TODO(ta-review)
    "city.photo": "புகைப்படம்: {url}", // TODO(ta-review)
    "replay.feed.heard": "பின்னிருப்பவர் கேட்டது எனக் குறித்தார்", // TODO(ta-review)

    "home.eyebrow": "தீம் 02 · இருசக்கர வாகன ஓட்டிகளைப் பாதுகாத்தல்", // TODO(ta-review)
    "home.title": "குழியில் இறங்கும் முன்பே கேளுங்கள்.", // TODO(ta-review)
    "home.lead": "ஓட்டிகளின் போன்கள் குழிகளை உணர்கின்றன, பின்னால் வருபவர்களை எச்சரிக்கின்றன, நகரத்தின் தற்போதைய அமைப்புகளுக்குத் தரவு தருகின்றன. குழி வரைபடம் ஒரு திறந்த தரவு ஓட்டம்; நகரம் ஏற்கனவே பயன்படுத்தும் கருவிகளில் இணைக்க வடிவமைக்கப்பட்டது.", // TODO(ta-review)
    "home.cta.replay": "மறு இயக்கம் கேளுங்கள்", // TODO(ta-review)
    "home.cta.map": "ஆபத்து வரைபடம்", // TODO(ta-review)
    "home.cta.ride": "பயணம் தொடங்கு", // TODO(ta-review)
    "home.hint": "மறு இயக்கம் ஒலியுடன் லேப்டாப்பில் இயங்கும். பயணத்திற்கு HTTPS வழியாக ஹேண்டில்பார் மவுண்டில் போன் தேவை.", // TODO(ta-review)
    "home.card.example": "ஓட்டியின் போனில் எச்சரிக்கை இப்படித் தோன்றும்", // TODO(ta-review)
    "home.card.timing": "மணிக்கு 40 கி.மீ வேகத்தில் குழிக்கு {m} மீ (சுமார் {s} வி) முன் எச்சரிக்கை", // TODO(ta-review)
    "home.stats.title": "இந்தச் சர்வரிலிருந்து நேரடியாக", // TODO(ta-review)
    "home.stats.rides": "பதிவான பயணங்கள்", // TODO(ta-review)
    "home.stats.km": "கி.மீ பயணம்", // TODO(ta-review)
    "home.stats.bumps": "உணரப்பட்ட அதிர்வுகள்", // TODO(ta-review)
    "home.stats.confirmed": "உறுதியான ஆபத்துகள்", // TODO(ta-review)
    "home.stats.retired": "சரிசெய்யப்பட்டவை", // TODO(ta-review)
    "home.stats.warn": "குரல் எச்சரிக்கைகள்", // TODO(ta-review)
    "home.how.title": "எப்படி இயங்குகிறது", // TODO(ta-review)
    "home.how.sub": "போனின் இயக்க உணரி குழியைக் கண்டறிகிறது; இரவிலும் மழையிலும் இயங்கும். ஒவ்வொரு படியும் எளிய, ஆவணப்படுத்திய விதி.", // TODO(ta-review)
    "home.how.1.t": "உணர்", // TODO(ta-review)
    "home.how.1.d": "கூர்மையான செங்குத்து அதிர்வு GPS இடம், வேகம், திசையுடன் பதிவாகிறது. போன் எந்தக் கோணத்திலும் இருக்கலாம்.", // TODO(ta-review)
    "home.how.2.t": "உறுதிசெய்", // TODO(ta-review)
    "home.how.2.d": "இரண்டு தனிப் பயணங்கள் தாக்கினால் ஆபத்து உறுதியாகிறது. பின்னர் சுத்தமாகக் கடந்தால் சரிசெய்யப்பட்டதாகக் கருதப்படும்.", // TODO(ta-review)
    "home.how.3.t": "எச்சரி", // TODO(ta-review)
    "home.how.3.d": "பின்னால் வருபவர்கள் நிறுத்த நேரம் இருக்கும்போதே சிறு எச்சரிக்கை கேட்கிறார்கள், தங்கள் பக்கச் சாலைக்கு மட்டும்.", // TODO(ta-review)
    "home.roles.title": "உங்கள் பங்கைத் தேர்ந்தெடுங்கள்", // TODO(ta-review)
    "home.role.ride.k": "ஓட்டி · போன்", // TODO(ta-review)
    "home.role.ride.d": "அதிர்வுகளை உணர்ந்து எச்சரிக்கைகளை இயக்கும். ஒருமுறை அமைத்தால் போதும்; ஓட்டும்போது தொடாதீர்கள்.", // TODO(ta-review)
    "home.role.map.k": "நகராட்சி · லேப்டாப்", // TODO(ta-review)
    "home.role.map.d": "ஒவ்வொரு ஆபத்தும் அதன் சான்றுடன், மதிப்பெண் காரணத்துடன், முதலில் சரிசெய்ய வேண்டிய பட்டியல்.", // TODO(ta-review)
    "home.role.replay.k": "நடுவர்கள் · லேப்டாப்", // TODO(ta-review)
    "home.role.replay.d": "பதிவான பயணத்தை இயக்கி உண்மையான எச்சரிக்கைகளைக் கேளுங்கள். போனும் பயணமும் தேவையில்லை.", // TODO(ta-review)
    "home.fix.title": "முதலில் சரிசெய்", // TODO(ta-review)
    "home.fix.sub": "இப்போது இருசக்கர வாகனங்களுக்கு மிக ஆபத்தானவை.", // TODO(ta-review)
    "home.fix.none": "இன்னும் ஆபத்துகள் இல்லை. பயணங்களைப் பதிவுசெய்யுங்கள் அல்லது bumpahead seed-demo இயக்குங்கள்.", // TODO(ta-review)
    "home.footer.event": "சாலைப் பாதுகாப்பு ஹேக்கத்தான் 2027 · CoERS, IIT மெட்ராஸ்", // TODO(ta-review)
    "home.footer.source": "மூலக் குறியீடு (GitHub இணைப்பு சமர்ப்பிப்பில் சேர்க்கப்படும்)", // TODO(ta-review)

    "ride.title": "பயணம்", // TODO(ta-review)
    "ride.intro": "பயணத்திற்கு முன் இங்கே எல்லாவற்றையும் அமையுங்கள். ஓட்டும்போது போனைத் தொடாதீர்கள்.", // TODO(ta-review)
    "ride.check.title": "பயணத்திற்கு முன்", // TODO(ta-review)
    "ride.check.mount": "போன் உறுதியாகப் பொருத்தப்பட்டுள்ளது (ஹேண்டில்பார், அல்லது காரில் டேஷ்போர்டு)", // TODO(ta-review)
    "ride.check.volume": "ஒலி அதிகம் (அல்லது இயர்போன்)", // TODO(ta-review)
    "ride.check.helmet": "ஹெல்மெட் அணிந்துள்ளேன் (இருசக்கர வாகனம்). பின்னிருப்பவர் அல்லது பயணிக்கு மூன்று குறிப் பொத்தான்களும் தெரியும்", // TODO(ta-review)
    "ride.check.secure": "பாதுகாப்பான இணைப்பு (HTTPS)", // TODO(ta-review)
    "ride.check.motion": "இயக்க உணரி உள்ளது", // TODO(ta-review)
    "ride.check.online": "இணையம் உள்ளது (இல்லாவிட்டாலும் பதிவாகும்)", // TODO(ta-review)
    "ride.check.test": "குரல் சோதனை", // TODO(ta-review)
    "ride.mode": "முறை", // TODO(ta-review)
    "ride.vehicle": "வாகனம்", // TODO(ta-review)
    "ride.vehicle.two_wheeler": "இருசக்கர வாகனம்", // TODO(ta-review)
    "ride.vehicle.car": "கார் (சோதனை மட்டும்: முடிவுகள் தனியாக, கார் மாற்றாக)", // TODO(ta-review)
    "ride.vehicle.bicycle": "மிதிவண்டி", // TODO(ta-review)
    "ride.mode.ride": "பயணம்: உணர்ந்து எச்சரி", // TODO(ta-review)
    "ride.mode.collect": "சேகரிப்பு: உணர மட்டும் (தரவுப் பயணம்)", // TODO(ta-review)
    "ride.mode.control": "கட்டுப்பாடு: எச்சரிக்கை பதிவு மட்டும், ஒலி இல்லை (A/B சோதனை)", // TODO(ta-review)
    "ride.voice": "குரல்", // TODO(ta-review)
    "ride.conditions": "சூழல்", // TODO(ta-review)
    "ride.raining": "இப்போது மழை", // TODO(ta-review)
    "ride.camera": "வீடியோ பதிவு (சேகரிப்பு முறை, பின் கேமரா)", // TODO(ta-review)
    "ride.start": "பயணம் தொடங்கு", // TODO(ta-review)
    "ride.start.blocked": "தொடங்க மேலே உள்ள மூன்றையும் டிக் செய்து வாகனத்தைத் தேர்ந்தெடுங்கள்.", // TODO(ta-review)
    "ride.pending": "முந்தைய பயணங்களின் {n} உருப்படிகள் அனுப்பக் காத்திருக்கின்றன.", // TODO(ta-review)
    "ride.status.safe": "பாதுகாப்பான பயணம்", // TODO(ta-review)
    "ride.status.collect": "சேகரிக்கிறது", // TODO(ta-review)
    "ride.status.control": "பயணம் (கட்டுப்பாடு)", // TODO(ta-review)
    "ride.status.nogps": "GPS-க்குக் காத்திருக்கிறது", // TODO(ta-review)
    "ride.status.offline": "இணையம் இல்லை: போனில் சேமிக்கிறது", // TODO(ta-review)
    "ride.mark": "MARK",
    "ride.mark.hint": "பின்னிருப்பவர் அல்லது பயணி: ஒவ்வொரு ஆபத்திலும் தட்டுங்கள்", // TODO(ta-review)
    "ride.stat.gps": "GPS",
    "ride.stat.speed": "கி.மீ/மணி", // TODO(ta-review)
    "ride.stat.bumps": "அதிர்வுகள்", // TODO(ta-review)
    "ride.stat.marks": "குறிகள்", // TODO(ta-review)
    "ride.stat.warn": "எச்சரிக்கைகள்", // TODO(ta-review)
    "ride.stat.queue": "அனுப்ப", // TODO(ta-review)
    "ride.stop": "நிறுத்து", // TODO(ta-review)
    "ride.stop.confirm": "நிறுத்த மீண்டும் தட்டுங்கள்", // TODO(ta-review)
    "ride.done.title": "பயணம் சேமிக்கப்பட்டது", // TODO(ta-review)
    "ride.done.duration": "நேரம்", // TODO(ta-review)
    "ride.done.km": "தூரம்", // TODO(ta-review)
    "ride.done.sent": "அனைத்தும் அனுப்பப்பட்டது.", // TODO(ta-review)
    "ride.done.waiting": "{n} பதிவேற்றங்கள் இணையத்திற்குக் காத்திருக்கின்றன. பின்னர் தானாக அனுப்பப்படும்.", // TODO(ta-review)
    "ride.done.send": "இப்போது அனுப்பு", // TODO(ta-review)
    "ride.done.download": "பயணத் தரவைப் பதிவிறக்கு", // TODO(ta-review)
    "ride.done.video": "வீடியோவைப் பதிவிறக்கு", // TODO(ta-review)
    "ride.done.new": "புதிய பயணம்", // TODO(ta-review)
    "ride.err.https": "இந்தப் பக்கத்தை HTTPS வழியாகத் திறக்க வேண்டும். docs/phone-testing.md பார்க்கவும்.", // TODO(ta-review)
    "ride.err.motion": "இயக்க உணரி அனுமதி மறுக்கப்பட்டது. உலாவி அமைப்புகளில் அனுமதித்து மீண்டும் முயலுங்கள்.", // TODO(ta-review)
    "ride.err.gps": "இருப்பிட அனுமதி மறுக்கப்பட்டது. இந்தத் தளத்திற்கு அனுமதித்து மீண்டும் முயலுங்கள்.", // TODO(ta-review)
    "ride.err.config": "சர்வரை அணுக முடியவில்லை, சேமித்த அமைப்புகளும் இல்லை. ஒருமுறை இணைத்தால் பின்னர் இணையமின்றியும் இயங்கும்.", // TODO(ta-review)
    "ride.err.generic": "தொடங்க முடியவில்லை: {msg}", // TODO(ta-review)
    "consent.title": "இந்த போன் எதைப் பகிரும் என்பதைத் தேர்வுசெய்யுங்கள்", // TODO(ta-review)
    "consent.intro": "BumpAhead பெயர், போன் எண் அல்லது கணக்கு எதையும் கேட்பதில்லை. இந்த போனுக்கு அதற்கு மட்டுமே தெரிந்த ஒரு சீரற்ற அடையாள எண் உண்டு.", // TODO(ta-review)
    "consent.rider.title": "ஓட்டுநர்", // TODO(ta-review)
    "consent.rider.body": "அதிர்வுகளும் அவற்றின் இடமும், அதிர்வின்றி கடந்த ஆபத்துகளும், எச்சரிக்கைகளும் மட்டுமே அனுப்பப்படும். பாதை, மூல இயக்கத் தரவு, வீடியோ எதுவும் இல்லை.", // TODO(ta-review)
    "consent.trial.title": "கள சோதனைப் பங்கேற்பாளர் (சோதனைப் பயணங்கள்)", // TODO(ta-review)
    "consent.trial.body": "உங்கள் பாதையும் (நொடிக்கு ஒரு புள்ளி, தொடக்க மற்றும் இறுதி 200 மீ நீக்கப்படும்), மூல இயக்கத் தரவும், நீங்கள் இயக்கினால் வீடியோவும் அனுப்பப்படும். BumpAhead-ஐச் சோதிக்க மட்டுமே. சோதனைப் பயணத்தில் சேர்ந்திருந்தால் மட்டும் இதைத் தேர்வுசெய்யுங்கள்.", // TODO(ta-review)
    "consent.keep": "மூலப் பாதை, இயக்கத் தரவு, வீடியோ {days} நாட்களுக்குப் பின் நீக்கப்படும். ஆபத்துகள் இருக்கும். இந்த போன் அனுப்பிய அனைத்தையும் பயணப் பக்கத்திலிருந்து எப்போது வேண்டுமானாலும் நீக்கலாம்.", // TODO(ta-review)
    "consent.continue": "தொடர்க", // TODO(ta-review)
    "consent.version": "ஒப்புதல் உரைப் பதிப்பு {v}. இது வடிவமைப்புக் குறிப்பு, சட்ட ஆலோசனை அல்ல.", // TODO(ta-review)
    "ride.level.label": "பகிரப்படும் தரவு", // TODO(ta-review)
    "ride.level.rider": "ஓட்டுநர்: அதிர்வுகள், சுத்தமான கடப்புகள், எச்சரிக்கைகள் மட்டும்", // TODO(ta-review)
    "ride.level.trial": "கள சோதனை: பாதை, மூல இயக்கத் தரவு, வீடியோவும்", // TODO(ta-review)
    "ride.level.change": "மாற்று", // TODO(ta-review)
    "ride.collect.trial": "சேகரிப்பு முறைக்கும் வீடியோவுக்கும் கள சோதனை நிலை தேவை.", // TODO(ta-review)
    "ride.delete": "என் தரவை நீக்கு", // TODO(ta-review)
    "ride.delete.confirm": "இந்த போன் சர்வருக்கு அனுப்பிய எல்லாப் பயணங்களையும் நீக்கவா? இதைத் திரும்பப் பெற முடியாது.", // TODO(ta-review)
    "ride.delete.done": "சர்வரிலிருந்து {n} பயணங்கள் நீக்கப்பட்டன.", // TODO(ta-review)
    "ride.delete.fail": "இப்போது நீக்க முடியவில்லை ({msg}). இணையம் இருக்கும்போது மீண்டும் முயலுங்கள்.", // TODO(ta-review)
    "ride.mark.pothole": "குழி", // TODO(ta-review)
    "ride.mark.breaker": "வேகத்தடை", // TODO(ta-review)
    "ride.mark.other": "மற்றவை", // TODO(ta-review)
    "ride.mark.other.hint": "மேன்ஹோல், இணைப்பு, கரடுமுரடான பகுதி", // TODO(ta-review)
    "ride.heard": "கேட்டது", // TODO(ta-review)
    "ride.heard.hint": "பின்னிருப்பவர் அல்லது பயணி: ஓட்டுநர் எச்சரிக்கையைக் கேட்டிருந்தால் தட்டுங்கள்", // TODO(ta-review)

    "warn.pothole": "முன்னால் குழி", // TODO(ta-review)
    "warn.speedbreaker": "முன்னால் வேகத்தடை", // TODO(ta-review)
    "warn.rough": "முன்னால் மோசமான சாலை", // TODO(ta-review)
    "warn.left": "இடது", // TODO(ta-review)
    "warn.centre": "நடுவில்", // TODO(ta-review)
    "warn.right": "வலது", // TODO(ta-review)

    "map.title": "ஆபத்து வரைபடம், முதலில் சரிசெய்ய வேண்டிய பட்டியல்", // TODO(ta-review)
    "map.filter.status": "நிலை", // TODO(ta-review)
    "map.filter.all": "அனைத்து செயலில் உள்ளவை", // TODO(ta-review)
    "map.filter.minDanger": "குறைந்தபட்ச ஆபத்து", // TODO(ta-review)
    "map.filter.retired": "சரிசெய்யப்பட்டவையும் காட்டு", // TODO(ta-review)
    "map.legend": "விளக்கம்", // TODO(ta-review)
    "map.legend.candidate": "சாத்தியம்: ஒரே ஓட்டி, எச்சரிக்கை இல்லை", // TODO(ta-review)
    "map.legend.retired": "சரிசெய்யப்பட்டது: பின்னர் சுத்தமாகக் கடந்தனர்", // TODO(ta-review)
    "map.list.title": "முதலில் சரிசெய்ய வேண்டியவை", // TODO(ta-review)
    "map.list.note": "இருசக்கர ஓட்டிகளுக்கு மிக ஆபத்தானவை முதலில். ஆபத்து மதிப்பெண் வெளிப்படையான விதி: அதிர்வு தீவிரம் × ஓட்டிகள் × இரவு அல்லது மழை. இது சரிபார்க்கப்பட்ட விபத்து மாதிரி அல்ல.", // TODO(ta-review)
    "map.list.count": "{n} ஆபத்துகள்", // TODO(ta-review)
    "map.csv": "CSV பதிவிறக்கு", // TODO(ta-review)
    "map.print": "அச்சிடு", // TODO(ta-review)
    "map.none": "பொருந்தும் ஆபத்துகள் இல்லை.", // TODO(ta-review)
    "map.col.rank": "#",
    "map.col.hazard": "ஆபத்து", // TODO(ta-review)
    "map.col.danger": "ஆபத்து அளவு", // TODO(ta-review)
    "map.col.riders": "ஓட்டிகள்", // TODO(ta-review)
    "map.col.status": "நிலை", // TODO(ta-review)
    "drawer.close": "விவரங்களை மூடு", // TODO(ta-review)
    "drawer.why": "இந்த மதிப்பெண் ஏன்", // TODO(ta-review)
    "drawer.severity": "தீவிரம்", // TODO(ta-review)
    "drawer.exposure": "ஓட்டிகள்", // TODO(ta-review)
    "drawer.condition": "இரவு / மழை", // TODO(ta-review)
    "drawer.formula": "ஆபத்து = 100 × தீவிரம் × ஓட்டிகள் × சூழல்", // TODO(ta-review)
    "drawer.riders": "தாக்கிய ஓட்டிகள்", // TODO(ta-review)
    "drawer.jolts": "{n} அதிர்வுகள்", // TODO(ta-review)
    "drawer.passes": "சுத்தமான கடப்புகள்", // TODO(ta-review)
    "drawer.confidence": "நம்பகத்தன்மை", // TODO(ta-review)
    "drawer.nightwet": "இரவு / மழை தாக்கங்கள்", // TODO(ta-review)
    "drawer.first": "முதலில் கண்டது", // TODO(ta-review)
    "drawer.last": "கடைசியாகக் கண்டது", // TODO(ta-review)
    "drawer.heading": "பயணத் திசை", // TODO(ta-review)
    "drawer.camera": "கேமரா சரிபார்ப்பு", // TODO(ta-review)
    "drawer.camera.none": "கேமராவால் சரிபார்க்கப்படவில்லை", // TODO(ta-review)
    "drawer.osm": "OpenStreetMap-இல் திற", // TODO(ta-review)

    "replay.title": "பதிவான பயணத்தை மீண்டும் இயக்கு", // TODO(ta-review)
    "replay.intro": "பதிவான GPS பாதையை போன் இயக்கும் அதே எச்சரிக்கைக் குறியீட்டின் வழியாக, அதே குரலுடன் இயக்குகிறது. ஒலியை இயக்குங்கள்.", // TODO(ta-review)
    "replay.ride": "பயணம்", // TODO(ta-review)
    "replay.play": "இயக்கு", // TODO(ta-review)
    "replay.pause": "இடைநிறுத்து", // TODO(ta-review)
    "replay.reset": "மீண்டும் தொடங்கு", // TODO(ta-review)
    "replay.speed": "வேகம்", // TODO(ta-review)
    "replay.voice": "குரல்", // TODO(ta-review)
    "replay.timeline": "பயண நேரக்கோடு", // TODO(ta-review)
    "replay.ready": "தயார்", // TODO(ta-review)
    "replay.end": "பயணம் முடிந்தது", // TODO(ta-review)
    "replay.riding": "பயணிக்கிறது", // TODO(ta-review)
    "replay.notrack": "இந்தப் பயணத்தில் GPS பாதை இல்லை", // TODO(ta-review)
    "replay.norides": "இன்னும் பதிவான பயணங்கள் இல்லை. bumpahead seed-demo இயக்குங்கள்.", // TODO(ta-review)
    "replay.hud.speed": "வேகம்", // TODO(ta-review)
    "replay.hud.dwarn": "எச்சரிக்கும் தூரம்", // TODO(ta-review)
    "replay.hud.next": "அடுத்த ஆபத்து", // TODO(ta-review)
    "replay.hud.time": "பயண நேரம்", // TODO(ta-review)
    "replay.feed": "எச்சரிக்கைகள்", // TODO(ta-review)
    "replay.feed.row": "{text} · {v} கி.மீ/மணி வேகத்தில் {m} மீ முன் (சுமார் {s} வி)", // TODO(ta-review)
    "replay.note": "மறு இயக்கம் இன்றைய ஆபத்து வரைபடத்தைப் பயன்படுத்துகிறது. வட்டம் தற்போதைய வேகத்தில் எச்சரிக்கும் தூரத்தைக் காட்டுகிறது. 1×, 4× வேகத்தில் குரல் ஒலிக்கும்; 8×-இல் பேனர் மட்டும்.", // TODO(ta-review)
    "replay.compare.title": "ஒப்பீடு: எச்சரிக்கப்பட்டவர்கள் வேகம் குறைக்கிறார்களா?", // TODO(ta-review)
    "replay.compare.sub": "உறுதியான ஆபத்துகளை நெருங்கும்போது சராசரி வேகம்: எச்சரிக்கை ஒலித்த பயணங்கள், கட்டுப்பாட்டுப் பயணங்களுடன்.", // TODO(ta-review)
    "replay.compare.x": "ஆபத்துக்கு முன் மீட்டர்", // TODO(ta-review)
    "replay.compare.y": "கி.மீ/மணி", // TODO(ta-review)
    "replay.compare.ride": "எச்சரிக்கப்பட்டது (பயணம்)", // TODO(ta-review)
    "replay.compare.control": "எச்சரிக்கை இல்லை (கட்டுப்பாடு)", // TODO(ta-review)
    "replay.compare.none": "அதே ஆபத்துகளில் குறைந்தது ஒரு பயணமும் ஒரு கட்டுப்பாட்டுப் பயணமும் தேவை.", // TODO(ta-review)
  },
};

const KEY = "bumpahead.lang";

/** Current interface language: "en" or "ta". */
export function lang() {
  const saved = localStorage.getItem(KEY);
  return saved === "ta" || saved === "en" ? saved : "en";
}

/**
 * Translate a key; {name} placeholders are filled from vars. Falls back to English, then the key.
 * Pass `in_` to force a language (the voice banner follows the voice language).
 */
export function t(key, vars = {}, in_ = lang()) {
  const s = STRINGS[in_]?.[key] ?? STRINGS.en[key] ?? key;
  return s.replace(/\{(\w+)\}/g, (_, k) => (k in vars ? String(vars[k]) : `{${k}}`));
}

/** Fill every [data-i18n] element under root and set <html lang>. */
export function applyI18n(root = document) {
  document.documentElement.lang = lang();
  for (const el of root.querySelectorAll("[data-i18n]")) {
    const attr = el.dataset.i18nAttr;
    if (attr) el.setAttribute(attr, t(el.dataset.i18n));
    else el.textContent = t(el.dataset.i18n);
  }
}

/** Switch language, save it on this device and refresh the page text. */
export function setLang(l) {
  localStorage.setItem(KEY, l === "ta" ? "ta" : "en");
  applyI18n();
  document.dispatchEvent(new CustomEvent("langchange", { detail: lang() }));
}

/** Every string table, for the test that checks both languages define the same keys. */
export const _strings = STRINGS;
