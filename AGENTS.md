# Engineering Analysis & Technical Publication Standards

This project adheres to elite motorsport systems engineering and technical communication standards. Every agent working in this workspace must follow these rules without exception.

---

## 1. Ground Truth & Modeling Discipline

1. **Synthetic Model vs. Private Telemetry:**
   - F1 teams keep battery State of Charge (SoC), ERS energy flows, and cell electro-thermal states strictly confidential.
   - **Never** claim or imply possession of proprietary constructor telemetry.
   - Always state: *"I reconstructed this from first principles using a forward lap simulation model..."*
   - All generated figures must carry the subtitle: `Forward Dynamics Simulation Output (Not Constructor Telemetry)`.

2. **Energy Conservation & Physical Ceilings:**
   - Energy cannot change without power flowing: $\frac{dE}{dt} = -P \implies \Delta E = \int P \, dt$. If a battery buffer drains, power must be deployed or dissipated.
   - Under FIA 2026 Technical Regulations, MGU-K regen is strictly capped at **350 kW** ($P_{\text{regen}} \le 350\text{ kW}$).
   - Theoretical kinetic energy recovery ceiling: $E_{\text{recovered}} \le 350\text{ kW} \times \Delta t \times \eta_{\text{regen}}$.
     - Over $0.4\text{ s}$ at $\eta = 0.92$: maximum possible recovery is **$\le 0.13\text{ MJ}$**.
     - Over $2.1\text{ s}$ at $\eta = 0.92$: maximum possible recovery is **$\approx 0.67–0.70\text{ MJ}$**.
   - Any figure or claim quoting numbers outside these physical bounds is an automatic error.

3. **Speed Tapering & Aerodynamic Boundaries:**
   - Peak speeds must be validated against real radar/speed-trap data (e.g. 2026 Las Vegas GP top speed was $320.6\text{ km/h}$ for Mercedes, not $>350\text{ km/h}$).
   - **FIA Article 5.4.8 Standard Taper:** Boost derates linearly from $350\text{ kW}$ at $290\text{ km/h}$ to $0\text{ kW}$ at $355\text{ km/h}$.
   - **FIA Article 5.4.9 Manual Override Mode (MOM):** Chaser within $1.0\text{ s}$ holds $350\text{ kW}$ up to $337\text{ km/h}$ before tapering to $0\text{ kW}$ at $355\text{ km/h}$.

---

## 2. Technical Narrative & Attribution Discipline

1. **Driver vs. Team Divergence:**
   - When driver statements and team reports diverge (e.g. Antonelli reporting disrupted harvesting vs. Mercedes reporting an inadvertent deployment), acknowledge both mechanisms honestly (*"Whether the throttle blip triggered an inadvertent deployment or suppressed regen..."*).
   - Quote primary sources directly without inventing psychological motives (e.g., *"reapplied some throttle to keep a little bit of speed"*).

2. **Separation of Isolated Model Deltas vs. Total Track Time Loss:**
   - Always separate the model's isolated power deficit from the total track time loss.
   - Example: *"He lost one to two seconds on the run to Turn 1 by his own account (my model isolates ~0.9 s from the power deficit alone)..."*
   - Do not speculate on unverified external causes (e.g., curb hesitation or dirty air) unless supported by telemetry or driver statements.

3. **Fair Accounting of Engineering Trade-Offs:**
   - When proposing control strategies (such as a $0.3\text{ MJ}$ "floor reserve"):
     - Quantify both the cost and the benefit using the simulation model.
     - Example: *"paying a ~0.17 s straightaway premium to recover ~0.37 s out of the chicane in my model"*.
     - Frame the strategy operationally (e.g. arming the reserve tactically when attacking or in Overtake range, rather than imposing it on every standard lap).

---

## 3. Visual & Plotting Standards

1. **Unobstructed Data Regions:**
   - Never allow legends or text boxes to overlap active curves, braking plunges, or curve divergence zones.
   - In 3-panel figures, place legends in mathematically empty quadrants (e.g. lower-right of power plots where $P \le 0$ at $t > 5\text{ s}$, or lower-right of speed plots where $v \le 200\text{ km/h}$ at high time).

2. **Visual Spacing in Narrow Time Windows:**
   - For narrow phases (e.g. a $0.7\text{ s}$ lift window spanning $<5\%$ of axis width), use compact numbered pill badges (`① Lift`, `② T14 Braking`) rather than long horizontal text strings that collide with neighboring columns.

3. **Label Consistency:**
   - Every metric reported in callout boxes or annotations must match the values shown on the axes and in the accompanying text.

---

## 4. Voice, Tone & Constraints

- **Strict First-Person Singular:** Use **"I"** and **"my model"**. Never use corporate or team "we".
- **Down-to-Earth Tone:** Write as a practicing motorsport controls / systems engineer speaking to peers. Avoid marketing buzzwords, hype, or superficial race commentary.
- **Character Budget Discipline:** For platforms with character limits (e.g. LinkedIn's 3,000 characters), maintain a strict safety margin (target: 2,800–2,950 characters).

---

## 5. Human-Authentic Writing & Anti-AI-Detector Standards

Modern AI classifiers (such as Pangram 4 and platform-level MoE detector models) use hard-negative mining on synthetic mirrors to flag AI-generated text. Simply removing a few superficial clichés is insufficient. Every post generated in this repository must pass both a **Surface-Level Blacklist** and a **Deep-Level Structural Blacklist**.

---

### A. Surface-Level Blacklist (Lexical & Punctuation)

1. **Banned AI Vocabulary:**
   - *Never use:* `delve`, `testament`, `pivotal`, `beacon`, `game-changer`, `tapestry`, `crucial`, `vital`, `demystify`, `unravel`, `deep dive`, `paramount`, `underscores`, `speaks volumes`, `navigating`, `fostering`, `harnessing`, `spearheading`, `interplay`, `synergy`, `paradigm shift`, `plethora`, `myriad`, `nuanced`, `holistic`, `seamlessly`, `revolutionize`, `fosters`, `unpacks`.
2. **Banned Rhetorical Framing:**
   - *Never use:* *"It's not just about X, it's about Y"*, *"In a world where..."*, *"Here's the thing:"*, *"Here's the kicker:"*, *"Let that sink in."*, *"At the end of the day..."*, *"Fast forward to..."*, *"Here's what caught my eye:"*, *"Want to know why?"*.
3. **Punctuation & Formatting Restrictions:**
   - **Em dashes (`—`):** Hard cap of **maximum 1 per entire post** (prefer zero). Break into distinct sentences, commas, or parentheses instead.
   - **No Symmetrical Bolded Bullet Prefixes:** Never use formulaic prefixes like `**1. The [Concept]:**`, `**The Lesson:**`, `**Why It Matters:**`, or `**The Takeaway:**`.
   - **Zero Emojis:** Absolutely no pointing emojis (`👇`, `👉`), rocket ships (`🚀`), lightbulbs (`💡`), fire (`🔥`), or lightning bolts (`⚡`). Real systems engineers do not use cartoon pictograms to annotate motorsport controls logic.

---

### B. Deep-Level Structural Blacklist (Cognitive AI Patterns)

1. **Banned Opening: The "Observational Observer" Persona:**
   - *Banned:* *"Watching the Las Vegas Grand Prix, one moment stood out to me from a systems engineering perspective:"* or *"I recently analyzed..."*.
   - *Enforced Human Opening:* Open directly in the middle of the technical event or friction:
     - Example: *"Lifting off the throttle at 315 km/h shouldn't cost you a podium, but under the 2026 regulations, pedal modulation is directly coupled to propulsive survival."*
2. **Banned Architecture: Symmetrical Numbered Lists:**
   - AI instinctively formats the body into balanced `1. ...` and `2. ...` blocks of equal length and grammar.
   - Real human technical writing is **asymmetric and bursty**. Write narrative paragraphs with uneven momentum: a dense paragraph of math and physical limits followed by a sharp, single-sentence operational reality.
3. **Banned Transition: The Restatement / Summary Pivot:**
   - *Banned:* *"What this makes clear is that in 2026, energy harvesting is no longer just..."* or *"The core takeaway from this is..."*.
   - Human prose does not announce that a conclusion is coming. State the engineering consequence directly.
4. **Banned Closing: The Polite Engagement Poll:**
   - *Banned:* *"I'm curious how controls engineers working on [topic] approach this: How do you balance X with Y?"*.
   - *Enforced Human Closing:* Conclude on a hard engineering dilemma, an unvarnished operational trade-off, or simply stop once the technical point is made:
     - Example: *"If your calibration strategy assumes a driver will never touch the pedal to adjust gap mid-straight, you haven't written a control law—you've written a trap."*

---

### C. Technical Grounding (Detector Blind Spots)

- Classifiers struggle against dense, domain-specific reality. Always saturate the prose with:
  - Exact quantities with units: $350\text{ kW}$, $290\text{ km/h}$, $0.3\text{ MJ}$, $\frac{dE}{dt}$, $I^2R$, $0.86\text{ s}$, $9.0\text{ km/h}$.
  - Concrete regulation clauses: FIA Article 5.4.8, Article 5.4.9, Article C5.2.10 iii.
  - Deterministic visual code: Figures must be generated via Python/Matplotlib scripts (`render/abudhabi_2026_plot.py`, `render/incident_plot.py`) rather than generative AI imagery.

---

## 6. Post-Creation & Editorial Graphic Playbook (Abu Dhabi 2026 Lessons)

Every future LinkedIn post and companion figure must follow these operational lessons:

### A. Single-Thesis Value & Epistemic Honesty
1. **One Post, One Transferable Engineering Claim:** Focus on a clear energy/controls trade-off for automotive, battery, and powertrain peers (e.g., *Overtake Mode trades borrowed pack energy for straight-line speed*), using the race moment as a concrete example rather than writing a lap-by-lap race recap.
2. **No Circular Fits:** Never tune parameters to match an observed driver speed and present the output as validation. If a baseline is assumed or tuned, label it `assumed` explicitly or omit it.
3. **Separate Data, Assumptions, and Outputs:**
   - Clearly distinguish **OpenF1 data** (`intervals`, `date_start`, `car_data` peaks), **assumptions** (fuel load, entry SoC, `~60% RH` for air density), and **model outputs** (`Vmax`, `empty_at`, sector time).
   - Never write *"calibrated to OpenF1"* when only weather comes from OpenF1; write *"OpenF1 session conditions"*.
   - Do not claim full-lap consequences from a single-straight model; frame unmodeled full-lap behavior as an open engineering question.
4. **2026 Rules Accuracy:**
   - **No DRS in 2026:** Overtake Mode replaced DRS; always refer to DRS in the past tense.
   - **+0.5 MJ Harvesting Allowance:** Overtake Mode allows up to `0.5 MJ` of additional *harvesting* per lap (Article C5.2.10 iii), not free extra deployment.
   - **Taper Caveat:** Published sources differ on where standard taper hits zero (`~345–355 km/h`); state clearly which curve the model implements (`290–355 km/h`).
   - **Close Energy Balances:** Always account for internal battery $I^2R$ and inverter losses ($E_{\text{init}} - E_{\text{shaft}} + E_{\text{regen}} - E_{\text{loss}} = E_{\text{end}}$).

### B. LinkedIn Formatting & First-Comment Split
- **Plain Text Only:** Strip all markdown backticks (`` ` ``) and `*asterisks*` before finalizing LinkedIn `.md` files.
- **Tight Main Post (~1,600–2,000 chars, ≤4 hashtags):** Keep the main post focused on the core claim and trade-off; move regulation citations, atmospheric/loss breakdowns, and repo links into a **First Comment**.

### C. Light-Mode Editorial Graphic Standards
1. **Light Mode Over Dark Neon:** Use the shared editorial module `render/editorial_style.py` (`#FFFFFF` / `#FAFAFA`, `#0F172A` ink, `#E2E8F0` gridlines, royal blue `#1D4ED8` vs. neutral slate `#64748B` dashed, crimson `#B91C1C` kicker) for high mobile readability and consistent visual identity across all figures.
2. **Plain Track Terminology:** Use universally understood corner/straight names (e.g., *"Turn 7–9 straight"*) instead of obscure local circuit names.
3. **Lead With the Key Signal:** Place the primary engineering panel on top at larger height (e.g., **Usable Battery Energy** at `1.25x` above **Speed** at `1.0x`), and title the chart around what the simulation actually shows (never promise an overtake if the plot only shows two cars on a straight).
4. **Exact Shading & Region Labels:** Start braking-zone shading at the **simulated braking onset** (`mguk_power_kw < 0` / speed drop) rather than corner apex geometry alone, and label key regimes (e.g., *"Pack empty: no deployment"*) directly in unobstructed space.
5. **Visual Provenance Encoding:** Whenever a figure combines OpenF1 measurements, simulation outputs, and assumed baseline parameters, visually distinguish them using `PROVENANCE_STYLES` / `add_provenance_legend()` (`Observed (OpenF1)` solid dark circle vs. `Model Output` blue curve vs. `Assumed Input` hollow violet diamond) and include the mandatory `Forward Dynamics Simulation Output (Not Constructor Telemetry)` footer via `add_editorial_footer()`.
6. **Energy Waterfalls & Break-Even Panels:** Prefer `plot_energy_waterfall()` when decomposing energy balances ($E_{\text{start}} - E_{\text{deploy}} - E_{\text{loss}} + E_{\text{regen}} = E_{\text{end}}$, enforced to closure) and `plot_breakeven_curve()` when showing sensitivity thresholds.

### D. Analytical Rigor & Publishing Cadence (2027+ Playbook)
1. **Break-Even Thresholds Over Single-Point Estimates:** Do not rely solely on a single simulated run under one assumed starting SoC or fuel load. Sweep the key unknown parameter (e.g., entry SoC, tow/drag delta, or regen efficiency) to state a **transferable break-even threshold** (e.g., *"minimum entry SoC required to avoid hitting 0.00 MJ before Turn 9 braking"*).
2. **Topic Sourcing Beyond Race Recaps:** Balance post-race reconstructions with (a) **pre-race constraint previews** (Saturday night after Quali using live OpenF1 weather/speed traps), (b) **audit/myth-busting checks** of viral broadcast or social claims, and (c) **off-season cross-circuit syntheses** across all 24 tracks.
3. **Steady Cadence Over Batch Drops:** Publish on a predictable rhythm tied to live race weekends (Saturday constraint preview or Monday/Tuesday post-race audit) and flagship cross-season syntheses during the off-season, rather than batch-dropping multiple posts at once.



