# First Issue Finder

**Pick your skills, get 3 real open-source issues you can fix today—with a plain-language explanation of why each fits and step-by-step guidance to start.**

---

## The Problem
Open-source contribution is one of the best ways for students to build real-world coding experience and a strong GitHub profile, yet most beginners stall before writing a single line of code:
- **Too many repositories:** Hard to tell which projects are active and welcoming to newcomers.
- **Unclear scope:** An issue can look simple and turn out to require deep codebase knowledge.
- **Skill mismatch:** A Python beginner can lose hours on an issue that actually requires Docker or Rust.
- **Unfamiliar workflow:** Forking, cloning, branching, and opening a pull request feel intimidating without clear steps.

## The Solution
First Issue Finder requires zero login or account setup:
1. **Select your skills** (e.g., Python, HTML, JavaScript) and click **Find my repos**.
2. **Fetch live issues:** Queries GitHub's public Search API for open, unassigned issues labeled `good first issue` in your chosen languages, keeping at most one issue per repository.
3. **AI ranking & guidance:** Sends candidate issues to Gemini (`gemini-2.5-flash`) with structured JSON output to select the 3 best beginner-sized matches, explain in plain language why each fits, and generate 4–5 concrete starter steps.
4. **Start today:** Click the issue link to jump straight to GitHub and make your first contribution.

---

## Architecture & Pipeline

```text
[Frontend UI] ---> get_picks(skills) ---> [GitHub REST Search API]
                                                   |
                                      (Deduplicate & cap ~15 issues)
                                                   |
[3 Issue Cards] <--- Structured JSON <--- [Gemini 2.5 Flash]
       ^
       |___ (Fallback safety net if offline or rate-limited)
