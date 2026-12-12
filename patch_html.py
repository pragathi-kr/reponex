"""
Run from the project folder:   python patch_html.py

Adds a live "Try it" section (skill chips, button, results cards) to static/index.html
and points the Get Started buttons to it. Keeps a backup in index.backup.html.
"""
import pathlib
import shutil

PAGE = pathlib.Path("static/index.html")
BACKUP = pathlib.Path("index.backup.html")

CSS = r"""
  /* ============ LIVE TOOL (added) ============ */
  .try-box{
    border:1px solid var(--line);border-radius:22px;
    background:linear-gradient(140deg,var(--burgundy),var(--espresso-2) 70%);
    padding:40px;
  }
  .chips{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 26px}
  .chip{
    font-family:'JetBrains Mono',monospace;font-size:.82rem;
    padding:9px 16px;border-radius:100px;cursor:pointer;
    border:1px solid var(--line);background:rgba(59,23,28,.4);color:var(--cream-dim);
    transition:all .2s ease;
  }
  .chip:hover{border-color:var(--copper);color:var(--cream)}
  .chip[aria-pressed="true"]{
    background:linear-gradient(135deg,var(--wine),var(--terracotta));
    color:var(--cream);border-color:transparent;box-shadow:0 4px 18px rgba(100,31,43,.45);
  }
  .try-status{margin-top:18px;font-size:.92rem;color:var(--cream-dim);min-height:1.5em}
  .try-status.error{color:#D9A79E}
  #find-btn:disabled{opacity:.6;cursor:wait;transform:none}
  .results{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;margin-top:28px}
  .results .issue .why{font-size:.9rem;color:var(--cream)}
  .results .issue .how-title{font-size:.74rem;font-family:'JetBrains Mono',monospace;color:var(--copper);letter-spacing:.08em}
  .results .issue ol{padding-left:1.15rem;font-size:.86rem;color:var(--cream-dim);display:grid;gap:5px}
  .results .issue .btn{align-self:flex-start;margin-top:auto}
  @media (max-width:1020px){.results{grid-template-columns:1fr}}
  @media (max-width:560px){.try-box{padding:26px 20px}.try-box .btn{width:100%;justify-content:center}}
"""

HTML = r"""
  <!-- TRY IT (added) -->
  <section id="try" style="padding-top:0">
    <div class="sec-head reveal">
      <div class="sec-kicker">Try it now</div>
      <h2>Pick your skills. Get 3 issues you can start today.</h2>
      <p>No login. RepoNex searches live GitHub issues and explains why each one fits you.</p>
    </div>
    <div class="try-box reveal">
      <div class="chips" id="skill-chips" role="group" aria-label="Your skills">
        <button type="button" class="chip" aria-pressed="false" data-skill="Python">Python</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="JavaScript">JavaScript</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="TypeScript">TypeScript</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="Java">Java</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="C++">C++</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="C">C</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="HTML">HTML</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="CSS">CSS</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="Go">Go</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="Rust">Rust</button>
        <button type="button" class="chip" aria-pressed="false" data-skill="SQL">SQL</button>
      </div>
      <button type="button" class="btn btn-primary btn-lg" id="find-btn">Find my issues</button>
      <p class="try-status" id="try-status" role="status" aria-live="polite"></p>
    </div>
    <div class="results" id="results"></div>
  </section>

  """

JS = r"""
  // ============ LIVE TOOL (added) ============
  (function () {
    var chips = document.querySelectorAll('#skill-chips .chip');
    var btn = document.getElementById('find-btn');
    var statusEl = document.getElementById('try-status');
    var results = document.getElementById('results');

    chips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        var on = chip.getAttribute('aria-pressed') === 'true';
        chip.setAttribute('aria-pressed', on ? 'false' : 'true');
      });
    });

    function selectedSkills() {
      return Array.from(chips)
        .filter(function (c) { return c.getAttribute('aria-pressed') === 'true'; })
        .map(function (c) { return c.getAttribute('data-skill'); });
    }

    function setStatus(text, isError) {
      statusEl.textContent = text;
      statusEl.className = 'try-status' + (isError ? ' error' : '');
    }

    function el(tag, className, text) {
      var node = document.createElement(tag);
      if (className) node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    }

    function render(picks) {
      results.innerHTML = '';
      picks.forEach(function (p) {
        var card = el('article', 'issue');

        var top = el('div', 'issue-top');
        top.appendChild(el('span', 'repo', p.repo));
        top.appendChild(el('span', 'match', 'AI pick'));
        card.appendChild(top);

        card.appendChild(el('p', 'why', p.why_it_fits));
        card.appendChild(el('div', 'how-title', 'HOW TO START'));

        var list = el('ol');
        (p.steps || []).forEach(function (s) { list.appendChild(el('li', '', s)); });
        card.appendChild(list);

        var link = el('a', 'btn btn-primary', 'Open issue on GitHub');
        link.href = p.url;
        link.target = '_blank';
        link.rel = 'noopener';
        card.appendChild(link);

        results.appendChild(card);
      });
    }

    btn.addEventListener('click', function () {
      var skills = selectedSkills();
      if (skills.length === 0) {
        setStatus('Pick at least one skill to start.', true);
        return;
      }

      btn.disabled = true;
      results.innerHTML = '';
      setStatus('Searching GitHub for issues that match you. This takes about 20 seconds.', false);

      var controller = new AbortController();
      var timer = setTimeout(function () { controller.abort(); }, 90000);

      fetch('/api/picks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ skills: skills }),
        signal: controller.signal
      })
        .then(function (res) {
          if (!res.ok) throw new Error('bad response');
          return res.json();
        })
        .then(function (picks) {
          if (!Array.isArray(picks) || picks.length === 0 || picks[0].repo === 'example/repo') {
            setStatus('Could not load live results right now. Please try again in a minute.', true);
            return;
          }
          render(picks);
          setStatus('Your matches for ' + skills.join(', ') + '. Read the issue before you start.', false);
          results.scrollIntoView({ behavior: 'smooth', block: 'start' });
        })
        .catch(function () {
          setStatus('Something went wrong. Check your connection and try again.', true);
        })
        .finally(function () {
          clearTimeout(timer);
          btn.disabled = false;
        });
    });
  })();
"""

# (old text, new text) for single-line edits
REPLACEMENTS = [
    ('<a href="#cta">Get Started</a>', '<a href="#try">Try It</a>'),
    ('<a href="#cta" class="btn btn-primary">Get Started</a>',
     '<a href="#try" class="btn btn-primary">Get Started</a>'),
    ('<a href="#cta" class="btn btn-primary btn-lg">Get Started</a>',
     '<a href="#try" class="btn btn-primary btn-lg">Get Started</a>'),
    ('<a href="#top" class="btn btn-primary btn-lg">Get Started \u2014 It\'s Free</a>',
     '<a href="#try" class="btn btn-primary btn-lg">Get Started \u2014 It\'s Free</a>'),
    ('<div class="sec-kicker">Recommended for you</div>',
     '<div class="sec-kicker">Sample preview</div>'),
]


def main():
    if not PAGE.exists():
        print("Could not find static/index.html. Put the page there and run again.")
        return

    html = PAGE.read_text(encoding="utf-8")

    if 'id="find-btn"' in html:
        print("Already patched. Nothing to do.")
        return

    shutil.copy(PAGE, BACKUP)
    print("Backup saved as", BACKUP)

    # CSS before </style>
    if "</style>" in html:
        html = html.replace("</style>", CSS + "</style>", 1)
        print("OK   added CSS")
    else:
        print("FAIL could not find </style>")

    # Tool section before the How it works section
    marker = "<!-- HOW IT WORKS -->"
    if marker in html:
        html = html.replace(marker, HTML + marker, 1)
        print("OK   added Try it section")
    else:
        print("FAIL could not find", marker)

    # JS before the closing </script>
    idx = html.rfind("</script>")
    if idx != -1:
        html = html[:idx] + JS + html[idx:]
        print("OK   added JavaScript")
    else:
        print("FAIL could not find </script>")

    # Button and link edits
    for old, new in REPLACEMENTS:
        if old in html:
            html = html.replace(old, new, 1)
            print("OK   updated:", old[:50])
        else:
            print("SKIP not found:", old[:50])

    PAGE.write_text(html, encoding="utf-8")
    print("Done. Now run: python server.py")


if __name__ == "__main__":
    main()