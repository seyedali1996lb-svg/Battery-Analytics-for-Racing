# How to Humanize Technical Posts: The Anti-AI-Detector & Engineering Excellence Standard

This document is the authoritative engineering specification for generating technical articles, LinkedIn posts, and public briefings within this repository. All automated post generation scripts (`briefings/linkedin_generator.py`), prompt templates, and AI agents operating in this workspace must strictly follow these rules to produce authentically human writing that bypasses modern AI classifiers (e.g. Pangram 4, platform-level MoE detectors) and resonates with senior systems and powertrain engineers.

---

## 1. Why Modern AI Detectors Flag Content

Removing superficial clichés (such as "delve", "genuinely", or em-dashes) is no longer enough to avoid platform penalties or AI detection.

### The Mechanism of Modern Detection (Pangram 4 Architecture)
1. **Classifier Architecture:** Modern detectors are Mixture-of-Experts (MoE) Transformers fine-tuned with Low-Rank Adaptation (LoRA) adapters.
2. **Training via Hard-Negative Mining with Synthetic Mirrors:**
   - Detectors are trained on millions of paired human documents and their exact "synthetic mirrors" (AI-generated mirrors matching the same topic, length, and style).
   - They optimize on "hard negatives" (formal essays, ESL writing, and technical reports wrongly flagged as AI) until the False Positive Rate (FPR) drops below $0.01\%$.
3. **What the Classifier Actually Detects:**
   - **Predictable Cadence & Symmetry:** AI models generate text with uniform sentence lengths, perfectly balanced paragraphs, and polite, orderly progressions.
   - **Formulaic Rhetorical Scaffolding:** LLMs default to recognizable structural crutches:
     - The "Observational Observer" opening (*"Watching X, one moment stood out from a systems perspective:"*).
     - The symmetrical numbered list (`1. The [Concept]:`, `2. The [Concept]:`).
     - The restatement pivot (*"What this makes clear is that in 2026..."*).
     - The polite audience polling question (*"I'm curious how controls engineers approach this: How do you balance X with Y?"*).
     - Emojis used as structural bullet markers or pointers (`👇`, `⚡`, `🚀`).

---

## 2. Surface-Level Blacklists (Lexical & Punctuation)

Every post must pass an automated and manual lexical scan against these blacklists.

### A. Banned Vocabulary
*Never use these words:*
```
delve, testament, pivotal, beacon, game-changer, tapestry, crucial, vital,
demystify, unravel, deep dive, paramount, underscores, speaks volumes, navigating,
fostering, harnessing, spearheading, interplay, synergy, paradigm shift, plethora,
myriad, nuanced, holistic, seamlessly, revolutionize, fosters, unpacks
```

### B. Banned Rhetorical Frames
*Never use these framing devices:*
- *"It's not just about X, it's about Y"*
- *"In a world where..."*
- *"Here's the thing:"*
- *"Here's the kicker:"*
- *"Let that sink in."*
- *"At the end of the day..."*
- *"Fast forward to..."*
- *"Here's what caught my eye:"*
- *"Want to know why?"*
- *"The truth is,"*

### C. Punctuation & Formatting Restrictions
1. **Em Dashes (`—`):** Hard ceiling of **maximum 1 per entire post** (prefer zero). Real technical writers use commas, parentheses, or separate sentences.
2. **Zero Pointing & Hype Emojis:** Absolutely no `👇`, `👉`, `🚀`, `💡`, `🔥`, `⚡`, or `🧠`. Real motorsport controls engineers do not annotate dyno or telemetry analysis with cartoon pictograms.
3. **No Symmetrical Bold List Prefixes:** Never use formulaic list prefixes like:
   - `**1. The [Concept]:**`
   - `**The Lesson:**`
   - `**Why It Matters:**`
   - `**The Takeaway:**`

---

## 3. Deep-Level Structural Blacklist (Cognitive AI Patterns)

Classifiers detect the underlying thought architecture of an LLM. Agents must unlearn the four standard LLM structural habits:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        BANNED AI TEMPLATE                              │
├────────────────────────────────────────────────────────────────────────┤
│ 1. OBSERVATIONAL HOOK: "Watching GP X, one moment stood out to me..."   │
│ 2. BALANCED BODY LIST: 1. The Energy Deficit  |  2. The Power Limit    │
│ 3. RESTATEMENT PIVOT:  "What this makes clear is that in 2026..."      │
│ 4. POLITE ENGAGEMENT:  "I'm curious how controls engineers do this...  │
│                        Drop your thoughts below 👇"                    │
└────────────────────────────────────────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                     ENFORCED HUMAN ARCHITECTURE                        │
├────────────────────────────────────────────────────────────────────────┤
│ 1. ABRUPT TECHNICAL FRICTION: Open directly in the physical problem.   │
│ 2. ASYMMETRIC NARRATIVE: Dense physics and math flowing into blunt      │
│    operational realities with uneven sentence momentum.                │
│ 3. NO ANNOUNCED TAKEAWAYS: Let the engineering consequences speak.     │
│ 4. HARD ENGINEERING PUNCHLINE: End on a calibration dilemma or trade-   │
│    off, without begging for comments.                                  │
└────────────────────────────────────────────────────────────────────────┘
```

### 1. Banned Opening: The "Observational Observer"
- **Banned:** *"Watching the Las Vegas Grand Prix, one moment stood out to me from a systems engineering perspective:"* or *"I recently analyzed the 2026 telemetry..."*
- **Enforced Human Opening:** Open directly in the middle of the technical event or friction:
  > *"Lifting off the throttle at 315 km/h shouldn't cost you a podium, but under the 2026 regulations, driver pedal modulation is directly coupled to propulsive survival."*

### 2. Banned Body: Symmetrical Numbered Lists
- **Banned:** Splitting the technical explanation into two or three artificially balanced numbered items of equal word count.
- **Enforced Human Body:** Write narrative paragraphs with uneven, human cadence:
  - A dense 3-sentence derivation of kinetic recovery physical ceilings ($350\text{ kW} \times 2.1\text{ s} \times 0.92 \approx 0.7\text{ MJ}$).
  - Followed by a sharp, punchy sentence on combustion power: *"Once you clear the traction limit at corner exit, running combustion alone cuts available acceleration power nearly in half (400 kW vs 750 kW)."*

### 3. Banned Transition: The Restatement / Summary Pivot
- **Banned:** *"What this makes clear is that in 2026, energy harvesting is no longer just a background task..."* or *"The core lesson from this is..."*.
- **Enforced Human Transition:** Human prose does not announce that a conclusion is coming. State the engineering consequence directly.

### 4. Banned Closing: The Polite Engagement Poll
- **Banned:** *"I'm curious how controls engineers working on [topic] approach this: How do you balance X with Y? Drop your thoughts below 👇"*
- **Enforced Human Closing:** Stop once the technical point is made, or conclude on an unvarnished engineering trade-off:
  > *"If an energy strategy assumes a driver will never modulate the pedal to manage a gap, it isn't an optimal control law. It's a failure mode waiting for a race."*

---

## 4. Exploiting Classifier Blind Spots (Technical Grounding)

Pangram and platform-level AI classifiers exhibit significantly higher error rates (and classify text as human) when processing:
1. **Specific Mathematical Formulas and Units:**
   - Always saturate posts with exact numbers: $350\text{ kW}$, $290\text{ km/h}$, $0.3\text{ MJ}$, $\frac{dE}{dt} = -P$, $I^2R$, $0.86\text{ s}$, $9.0\text{ km/h}$.
2. **Explicit Regulatory Clauses:**
   - Cite real rulebook articles: FIA Article 5.4.8 (Speed Taper), Article 5.4.9 (Manual Override Mode).
3. **Primary Source Divergence:**
   - Real events are messy. When driver debriefs and team engineering reports differ, present both honestly:
     > *"Whether Antonelli's throttle blip triggered an inadvertent deployment (as Mercedes reported) or suppressed the MGU-K regen trigger under braking, the physical window to recover energy was gone."*
4. **Bilateral Trade-Off Accounting:**
   - Never present an engineering feature (like a $0.3\text{ MJ}$ floor reserve) as free magic. State the exact cost and benefit calculated in the model:
     > *"holding that reserve back on the straight costs ~0.17 s in top-end speed, but pays back ~0.37 s out of the chicane when harvest fails."*

---

## 5. Visual Artifact Standards (Bypassing Image Detectors)

AI image detectors easily identify diffusion and generative AI graphics. However, custom HTML/SVG renderings and Python/Matplotlib charts pass as authentic human artifacts (`No AI`):

1. **Deterministic Code Generation:**
   - Every figure must be generated via a reproducible Python script (`render/incident_plot.py`) that numerically integrates the physics equations.
2. **Mandatory Subtitle:**
   - Every chart must include: `Forward Dynamics Simulation Output (Not Constructor Telemetry)`.
3. **Unobstructed Data Regions:**
   - Never allow legends or text callouts to overlap active curve divergence zones. Position legends in mathematically empty quadrants ($y < 0$ during cruising, or $v < 200\text{ km/h}$ at high time).
4. **Numbered Pill Badges:**
   - For narrow time phases ($<5\%$ of plot width), use compact numbered pills (`① Lift`, `② T14 Braking`) rather than long horizontal strings that collide.

---

## 6. Case Study: Before vs. After

### Before (AI-Templated Draft — Flags as AI)
```markdown
Watching the Las Vegas Grand Prix, one moment stood out to me from a systems engineering perspective:

At the end of Lap 49, Kimi Antonelli was running P2 right behind Max Verstappen...

1. The Turn 14 Recovery Window:
At the FIA 350 kW regen ceiling, my model estimates...

2. The Power-Availability Boundary:
In a ~53/47 hybrid era (400 kW ICE + 350 kW MGU-K)...

What this makes clear is that in 2026, energy harvesting is no longer just a background battery task...

I'm curious how controls engineers working on 800V motorsport and high-performance EV systems approach this:
How do you balance driver pedal freedom with automated kinetic energy preservation?

(Simulation output chart attached 👇)
```

### After (Human Engineering Publication — Classifies as Human)
```markdown
Lifting off the throttle at 315 km/h shouldn't cost you a podium, but under the 2026 regulations, driver pedal modulation is directly coupled to propulsive survival.

At the end of Lap 49 in Las Vegas, Kimi Antonelli was sitting in P2 right behind Max Verstappen. He lifted on the Strip straight to hold a 1.0 s gap and retain Overtake Mode for the final lap, then reapplied a touch of throttle to carry speed into Turn 14. By his account, the car reached the chicane with an empty battery and zero usable boost. He dropped to P4 down the start/finish straight as Norris and Piastri drove past, reporting a 1 to 2 second loss. My forward lap simulation isolates ~0.9 s of that from the power deficit alone.

The mechanics of that drop come down to the 53/47 split: 400 kW ICE against 350 kW MGU-K. Once you clear the traction limit at corner exit, running combustion alone cuts available acceleration power nearly in half (400 kW vs 750 kW). 

Whether Antonelli's throttle blip triggered an inadvertent deployment (as Mercedes reported) or suppressed the MGU-K regen trigger under braking, the physical window to recover energy was gone. At the FIA 350 kW ceiling, a full 2.1 s braking phase into Turn 14 can harvest roughly 0.7 MJ into the pack. Missing that window on an already depleted battery left the car with 0 kW electrical boost when it mattered most.

This points to a hard calibration dilemma in 2026 energy management. If an ECU uses rigid throttle thresholds that abort regen or trigger discharge the instant a driver breathes on the pedal, normal racecraft will starve the powertrain. 

You can calibrate pedal-blending hysteresis and lock a tactical 0.3 MJ floor reserve for corner exit. In my model, holding that reserve back on the straight costs ~0.17 s in top-end speed, but pays back ~0.37 s out of the chicane when harvest fails. If an energy strategy assumes a driver will never modulate the pedal to manage a gap, it isn't an optimal control law. It's a failure mode waiting for a race.

#Formula1 #F12026 #Powertrain #BatteryTech #ControlSystems #VehicleDynamics
```

---

## 7. Implementation Checklist for Agents & Automated Scripts

Before approving or publishing any technical briefing:
- [ ] **First-person singular:** strictly "I" and "my model" (zero "we").
- [ ] **No observational persona hook:** opens in media res with technical friction.
- [ ] **Zero banned vocabulary:** scanned against Section 2A.
- [ ] **Zero banned rhetorical frames:** scanned against Section 2B.
- [ ] **Em dash count:** $\le 1$ across the entire text.
- [ ] **Zero pointing/hype emojis:** no `👇`, `👉`, `🚀`, `💡`, `⚡`.
- [ ] **No symmetrical numbered headings:** body flows in asymmetric technical narrative.
- [ ] **No restatement/summary pivots:** consequences stated directly.
- [ ] **No polite polling closings:** ends on hard technical dilemma or punchline.
- [ ] **Explicit physical numbers & units:** $350\text{ kW}$, $290\text{ km/h}$, $0.3\text{ MJ}$, $\frac{dE}{dt}$.
- [ ] **Bilateral trade-off quantified:** costs and benefits both simulated.
- [ ] **Length safety margin:** 1,600–2,800 characters for LinkedIn (strictly $<3,000$; plain text without backticks or asterisks; `≤4` hashtags; move dense citations/loss breakdowns to First Comment).
- [ ] **Single-thesis & epistemic discipline (Abu Dhabi 2026):** one transferable engineering claim, zero circular fits, separate OpenF1 data vs. assumptions vs. model outputs, accurate 2026 rules (no DRS; `+0.5 MJ` additional *harvesting* allowance under Article C5.2.10 iii), and light-mode editorial graphics leading with the primary signal panel.
