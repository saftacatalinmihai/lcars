## 15. How a feature is built, and kept small {#sdlc}

For a feature of some size, an engineer can work through **/sdlc**: the engineer takes the order step by step, four checkers who did none of the work look at it, and you decide at three points. The aim is a codebase that grows slowly: each feature built from what is already there, so the next one costs less.

### What it does for you

- **The engineer** writes the feature down as a short brief and 3 to 10 checks it must pass ("when I say this, the app does that").
- **A critic** asks whether it should be built at all, and what the smallest version is. Its verdict is go, revise, simpler or no-go.
- **Your first decision (go or no-go)**: Number One brings you the summary: the problem, the smallest version, the risks, the verdict. Nothing is designed until you say go.
- **The engineer** plans it from the app's existing parts. If the plan needs something unusual (a new part of the server, a new library, more code than the budget), you are asked again; otherwise it goes on.
- **The engineer** builds it task by task, each check written first. **A reviewer** who did not build it reads the change, and **a tester** who did not build it runs the app's own test walks. Both see only the brief and the change, never the engineer's reasoning.
- **A demo**: pictures of the change on a phone and a desk, before and after, published in **Reports**{ui}, then checked against the app's look by a reviewer who did not make them.
- **Your last decision (acceptance)**: the release notes, the demo's link and the growth numbers. Say go, or what to change. Number One deploys it, as always.

### The growth line

Every deploy's outcome has one line starting `growth:`. It says how many lines of code the change added or removed, and how much of the code is repeated. Today it only warns: it never stops a deploy.

### The numbers are yours

The budgets are in `.sdlc/budgets.json` in the repository: the most lines a feature may add, the most per check, how much repetition is allowed, and whether the gate warns or stops. They are yours to change, by hand in an editor or with git. No Claude session can edit that file, or the other files the gate is made of, and that includes your own sessions in the repository: the rule is on everyone.

The same goes for the checks at the end of a turn: while an engineer is building a feature, its turn does not end until the app compiles and the code rules pass.
