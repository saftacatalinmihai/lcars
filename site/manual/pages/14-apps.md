## 14. Connected apps: the journal in Claude and ChatGPT {#apps}

Claude and ChatGPT can read your journal through its MCP server, a small program beside the journal's server. You sign each app in once, with the MCP passphrase. You can cut an app off at any time from **Connected apps**{ui}.

### What an app can and cannot see

- **It can** list, search and read your entries, your kinds and tags, and the journal's totals.
- **It never sees** a Secret entry: not its title, its text, or that it exists. It also never sees the crew's or Number One's entries, your settings, your files, the chats, or the calendar.
- **It cannot write, for now.** Adding and editing entries will come later. When it does, the sign-in page will ask you first, with the box unticked. ChatGPT on Plus or Pro stays read-only either way: that is OpenAI's rule for those plans.

Every sign-in, good or bad, is written down in that day's `mcp_log` entry.

### Add the journal to Claude

1. In Claude (on the web, in the desktop app or on the phone), open **Settings → Connectors** and choose **Add custom connector**.
2. Give it a name, such as LCARS, and the URL `https://lcars-mcp.<your tailnet>.ts.net/mcp`, your own tailnet's name in its middle (**Connected apps**{ui} shows it whole while no app has signed in). It has no port number: Claude only reaches the standard one. Then tap **Connect**.
3. A page titled **LCARS journal** opens. It names the app and, in large type, the place it sends you back to: **claude.ai**. If it shows any other place, stop.
4. Leave **Add and edit entries** unticked, type the MCP passphrase, and tap **Allow**.
5. Claude says it is connected. Ask it something like "What did I write in my journal yesterday?" Claude asks before using the connector, unless you tell it not to.

### Add it to ChatGPT

In ChatGPT, open **Settings → Apps & Connectors** (on Plus or Pro, turn on developer mode under **Advanced** if it asks). Add a connector with the same URL, then sign in on the same page, which should show **chatgpt.com**. ChatGPT reads only.

### From Claude Code or MCP Inspector

On a computer, Claude Code and MCP Inspector can connect too, with nothing of Anthropic's servers in between. In Claude Code, run `claude mcp add --transport http lcars https://lcars-mcp.<your tailnet>.ts.net/mcp`, then type `/mcp` and choose LCARS to sign in. In MCP Inspector, give it the same URL with the Streamable HTTP transport and choose **Connect**. Your browser opens the same sign-in page. This time it says it sends you back to **this computer (localhost)** or **this computer (127.0.0.1)**. That is right: the app is waiting on your own computer.

To test it from a terminal, with no app at all: on the server, `sudo python3 ~/lcars/scripts/mcp/admin.py mint` prints a read-only token that lasts an hour; on any computer, `bash try.sh` asks for it and tries the door step by step. The token gets its own **Direct test** card, so **Revoke**{ui} ends it.

### See and revoke them

Open **Connected apps**{ui}. Until an app has signed in, it shows only the URL to give one. It is under **More**{ui} on a phone, in the palette, behind the **@** key, or say "computer, connected apps". Each app is a card that shows:

- its name, and the place its sign-in sends you back to;
- whether it may only read;
- its first and last sign-in.

**Open today's log**{ui} opens the day's log.

To cut an app off, tap **Revoke**{ui}, or say "computer, revoke claude". The app loses access within 30 seconds, and its card says **Revoked**{ui}. To come back, it has to sign in again with the passphrase. If you said a name that fits two apps, the list opens and asks which one you meant.
