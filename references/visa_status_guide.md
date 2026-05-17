# Visa-status Q&A — what to answer on every job portal

This is the operational logic for filling out the recurring portal questions, branched by visa status. The skill's `generate_qa_bank.py` script uses this. Read it when a user has an unusual status, or when a portal phrases the questions in a way you haven't seen.

**Critical principle:** never misrepresent visa status on a job application. Verification happens later (background check, I-9, attorney review for H-1B transfer). Lies at the application stage become offer rescinded / fired-for-cause moments. Always answer honestly. The point of this guide is to answer accurately, not to game.

## The two questions every portal asks

Every Workday, Greenhouse, Lever, Ashby, iCIMS, Taleo form asks variants of these two questions. The phrasing varies but the underlying ask is the same.

### Question 1: "Are you legally authorized to work in the United States?"

This question is about *current* work authorization. Variants:
- "Are you legally authorized to work in the US?"
- "Do you have current work authorization for the United States?"
- "Are you eligible to work in the US?"

**The answer is YES for:** US Citizens, Permanent Residents (Green Card), H-1B holders, OPT EAD holders, STEM-OPT extension holders, L-2/H-4 EAD holders, asylees, refugees, TN visa holders (Canadian/Mexican).

**The answer is NO for:** People who don't yet have any work authorization (e.g., international students before OPT EAD is approved, applicants currently outside the US with no visa).

### Question 2: "Will you now or in the future require sponsorship for employment visa status?"

This is the question that filters. It's asking whether the employer would ever need to file paperwork (H-1B, GC). Variants:
- "Do you now or in the future require visa sponsorship?"
- "Will you require employer sponsorship to work in the US?"
- "Are you authorized to work in the US without sponsorship now and in the future?" *(this one is inverted — read carefully)*

**The honest answer for each status:**

| Status | Q1: Authorized now? | Q2: Need sponsorship now or future? |
|---|---|---|
| US Citizen | Yes | No |
| Permanent Resident (Green Card) | Yes | No |
| H-1B (current employer sponsoring) | Yes | Yes — need transfer + eventual GC sponsorship |
| H-4 with EAD | Yes | Yes — EAD is tied to spouse's status; need own H-1B/GC long-term |
| L-2 with EAD | Yes | Yes — same logic as H-4 |
| L-1 (transferee) | Yes | Yes |
| OPT (12 months post-graduation) | Yes | Yes — need H-1B before OPT expires |
| STEM-OPT (24-month extension) | Yes | Yes — need H-1B before STEM-OPT expires |
| TN (Canadian/Mexican professional) | Yes | Yes — TN is technically renewable but most employers treat it as needing sponsorship |
| E-3 (Australian) | Yes | Yes — similar to TN, renewable but treated as sponsorship |
| Asylee / Refugee | Yes | No (you have full work auth, no employer paperwork required) |

### The trap question: "Authorized to work WITHOUT sponsorship?"

A subset of portals phrase Question 2 *inverted*: "Are you legally authorized to work in the US without requiring sponsorship?" or "Are you authorized to work in the US for any employer without sponsorship now and in the future?"

This is asking the same thing as Question 2 above, but answered in reverse. Be careful:

| Status | Answer to "Authorized WITHOUT sponsorship?" |
|---|---|
| US Citizen | Yes |
| Green Card | Yes |
| H-1B | **No** |
| OPT | **No** (you're authorized *with* OPT sponsorship from CIS, but "without sponsorship" generally means free of any employer paperwork) |
| STEM-OPT | **No** |
| Asylee / Refugee | Yes |

Read the question twice. Misreading it produces an answer opposite to what's true.

## E-Verify employers

STEM-OPT extension requires the employer to be enrolled in E-Verify. Some portals ask: "Is your employer required to be E-Verify enrolled?" — for STEM-OPT, answer **Yes**.

E-Verify alone doesn't mean an employer sponsors visas. Many E-Verify employers do NOT sponsor H-1B. The two are different — don't conflate.

## How to read a JD for sponsorship signals

When deciding whether to apply, scan the JD for these phrases:

**Strong "no sponsorship" signals — almost certainly won't sponsor:**
- "Visa sponsorship is not available for this role"
- "Must be a US citizen"
- "US Persons only" (defense / cleared work)
- "Authorized to work in the US for any employer without sponsorship now or in the future"
- "Active Secret/Top Secret clearance required"
- "We are unable to sponsor work visas at this time"

**Weak signals — could go either way:**
- "E-Verify employer" (alone — doesn't prove sponsorship policy)
- "Must be able to pass a background check"
- "Authorized to work in the US" (without the "without sponsorship" qualifier — usually safe)

**Positive signals — likely sponsors:**
- "We sponsor H-1B visa transfers"
- "Visa sponsorship available"
- "Open to candidates requiring sponsorship"
- The company name is on the public USCIS H-1B sponsor list (Microsoft, Google, Meta, Amazon, Apple, NVIDIA, all the big consultancies, most large tech)

The skill's job-feed artifact (if available) has a sponsorship-detection feature that scans full JDs for these signals automatically.

## EEO and demographic questions

Every portal asks for demographic info (race/ethnicity, gender, veteran status, disability status). These are required by US federal law for federal contractors but the candidate can always decline.

**Default answers (always valid):**
- Race/Ethnicity: "Decline to self-identify"
- Gender: "Decline to self-identify"
- Veteran status: "I am not a protected veteran" (unless you are)
- Disability status: "I do not wish to answer" or "No" (unless you want to disclose for ADA accommodations)

The skill leaves these as "Decline to self-identify" by default. The user can override if they want to self-identify.

## Salary expectations

When asked, give a range, not a single number. The skill defaults to:
- New-grad SWE: $130K–$170K base
- Mid-level SWE/MLE: $160K–$220K base
- Senior SWE/MLE: $200K–$280K base
- Staff/Principal: $260K–$380K base

These are 2026 US tech market norms. Adjust per region (lower for non-coastal; higher for SF Bay).

If the form is a single field, put the midpoint of your range plus "negotiable based on total comp / equity."

## Other common form questions, with defaults

- **Earliest start date:** "2 weeks from offer acceptance" (or "negotiable")
- **Willing to relocate:** Default to whatever the user specified (per-role)
- **Willing to travel:** "Up to 25%" is a safe default
- **How did you hear about us?:** "Indeed" (or "LinkedIn" if that's how the user found it; pick honestly)
- **Have you applied here before?:** Honest — if no, say no; if yes, say yes and add the date if you remember
- **Referred by:** Blank unless the user has a real referral. Don't make one up.
