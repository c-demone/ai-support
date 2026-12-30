# AI support

One way of handling bug reports and requests for all my projects.

1. **Someone opens an issue.** GitHub Copilot sorts it: what kind it is, what's missing, whether it's already reported.
   It asks the reporter for what's missing, and looks again when they answer.
2. **It's `ready`.** An assistant reads it with the code, finds the cause and proposes what to do. I hear about it on my phone.
3. **We discuss it** in that chat. Nothing is written until I say go.
4. **A pull request** with a test. I review and merge it.

| Label | Whose turn |
|---|---|
| `needs-triage` | Copilot's. If it couldn't, the assistant's |
| `needs-info` | The reporter's |
| `ready` | The assistant's |
| `proposed` | Mine |

The labels are made the first time they're needed ([`setup/labels.yml`](setup/labels.yml)).

## What it can't do

- Copilot has no tools and no access to the repository. It gets the report's text and answers a few fixed questions; a
  [script](triage/triage.py) checks the answer, removes links and mentions, and adds the labels and comment.
- Nobody but me can start a fix, however the issue is worded.
- Nothing merges, releases or reads secrets by itself.
- At most 20 new issues a day and 3 rounds of questions each. Past that, or when Copilot's free requests run out, issues wait
  on `needs-triage`.
- Anything that looks like a security problem is labelled, and the reporter is sent to private reporting.

## Projects in several repositories

[`projects.json`](projects.json) says which repositories belong together and what each is for. An issue opened in the wrong one
is pointed out, and moved by hand. This repository is public, so private ones aren't listed here.

## Add a project

Any repository, new or old:

1. Copy [`setup/support.yml`](setup/support.yml) to `.github/workflows/support.yml`.
2. Add the secret `COPILOT_TOKEN`: a [fine-grained token](https://github.com/settings/personal-access-tokens/new) with one
   account permission, **Copilot Requests**, and no repository access.
3. If the project has more than one public repository, add them to `projects.json`.
