# Privacy

Everything happens on your machine. Reelterm makes no network requests.

## What a recording holds

A recording holds what the terminal **printed**, when, and its size in cells and pixels. It doesn't hold what you **typed**. Letters you type usually end up in it anyway, because the shell prints them back. When a program turns that off, as `sudo` and `ssh` do for passwords, nothing is stored.

The lines you give `reelterm live` pass through a folder beside the recording that only you can open. Each is deleted once it's read.

It doesn't store your environment, username, hostname or the command line. But programs print those. Most prompts show a username and a directory, and many shells also set the window title, which never shows in a film but is in the file.

A new recording is readable only by you (mode `0600`). On Windows it has the permissions of the folder it's in.

## Redaction

`render`, `still`, `screen`, `live` and `redact` look for secrets on the finished screen, where text that was colored, wrapped or typed a letter at a time reads as one piece. When a rule finds one anywhere in the recording, Reelterm hides it everywhere, including while it's half typed, cut off by the edge of a table, or half scrolled away. That holds for the whole recording, even if you film only part of it.

The built-in rules cover:

- keys with a known shape, from AWS, GitHub, GitLab, Slack, Google, Stripe, OpenAI, Anthropic, Groq, xAI, Perplexity, npm, PyPI, Docker, Hugging Face, SendGrid, Shopify, DigitalOcean, Linear, Notion, Supabase, Databricks, Tailscale and Telegram
- JSON web tokens, and `Bearer` and `Basic` headers
- PEM private keys, on many lines or on one as in JSON, and age keys
- values after `password`, `secret`, `token`, `api_key`, `SECRET_KEY` and similar names, after flags such as `--password`, and after `curl -u name:`
- passwords and tokens in URLs

Add your own with `--redact REGEX`, or `redact = [...]` in a [cut](cuts.md). If the pattern has a group, only the group is hidden:

```sh
reelterm render reel.cast --redact '\S+@corp\.example' --redact 'customer: (\w+)'
```

A film that hides something says so: `reel.mp4: 12.4 s at 1920x1080, made in 1.9 s, 2 secrets hidden`.

**Watch the film before you share it.** Rules can't know that `hunter2` in the middle of a sentence is a password, or that a customer's name shouldn't be there. A match that could be an ordinary word, because it's shorter than six characters or has only letters, is hidden only where a rule found it. That way `password=blue` doesn't blank out every "blue" on screen. And if a program breaks a secret over two lines itself, where the terminal didn't have to, the second line shows unless the secret is also seen whole.

Rules read text. They can't see into an image that a program shows in the terminal, so check those yourself.

Some programs send the terminal only the name of an image. The recording then takes a copy of the image, because it's often deleted right after. It copies nothing but PNG files, and files or shared memory that were made for the terminal to read.

## Sharing a recording

Films are redacted. Recordings aren't: the `.cast` file still holds everything. To share one, make a copy first:

```sh
reelterm redact reel.cast
```

This doesn't edit the recorded bytes. It draws each screen, blocks out the secrets, and writes a new recording from the result, so window titles, invisible sequences, overwritten text and images are gone too. The new copy is searched again before it's written, and if a rule still matches, you get an error and no file.

Playing a recording sends its bytes to your terminal, escape sequences included. Treat a stranger's `.cast` like a stranger's script. `render` is safe to use on one, because it draws the bytes itself.
