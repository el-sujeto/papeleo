# Maintaining Papeleo on GitHub

Santiago Flores (@santiagoflores97) makes the final merge decision. Contributors can fork the public repository and send pull requests. Give write access only to people the owner has approved. Keep Issues open for bugs and feature requests, Discussions off, and sensitive reports in the [private reporting process](../SECURITY.md).

## Before launch

Run `bash scripts/review-github.sh` from a trusted checkout with the owner's GitHub CLI account. It reads the canonical repository and reports counts for secrets and runners. Keep the output private. An unavailable endpoint is an unknown, even when other checks succeed. Review these settings in GitHub as well.

- **Collaborators** — verify the owner, approved writers, pending invitations, installed apps, webhooks and deploy keys. Check for any app that can change workflows or repository rules.
- **Actions → General** — set default workflow permissions to read-only, turn off approval of pull requests by Actions and require approval for all external contributors. Keep the spending limit at $0. Allow the pinned GitHub actions in the [PR workflow](../.github/workflows/pr.yml). Keep the dependency graph enabled. Review changes to workflow files before approving fork runs.
- **Actions → Runners** — use GitHub-hosted runners for public checks. No signing machine should be connected to the public repository. Inspect repository and environment secrets and variables. Keep signing keys, runner access and release permissions isolated in a private repository. Do not rely on workflow conditions to protect a runner that can execute modified workflows.
- **Security** — enable private vulnerability reporting, secret scanning and push protection where available. Confirm that a contributor can open the private form. Review old branches, tags, downloads, logs and artifacts separately. See the [source-only launch procedure](distribution.md#public-repository-checklist).

## Protect the default branch

The active setup uses an admin-only PR bypass for restricted updates and a separate PR rule blocking deletion and force pushes. Automated PR checks are advisory. The optional templates below add stricter requirements, including a manual status.

The JSON files are templates. Committing them does not activate GitHub protection. Private personal repositories need a plan that supports rulesets. Keep the project private until the controls are available and verified.

In **Settings → Rules → Rulesets → New ruleset → Import a ruleset**, import each file and check that enforcement is **Active**. Alternatively, with owner access, run each creation command once from a trusted checkout after checking for existing rules.

```sh
gh api repos/santiagoflores97/papeleo/rulesets --method POST --input .github/rulesets/main.json
gh api repos/santiagoflores97/papeleo/rulesets --method POST --input .github/rulesets/owner.json
gh api repos/santiagoflores97/papeleo/rules/branches/main
```

- [Main](../.github/rulesets/main.json) applies to everyone, including the owner. It blocks deletion and force pushes, requires a pull request, resolved threads and a successful check on an up-to-date head. No actor can bypass these requirements.
- [Owner](../.github/rulesets/owner.json) restricts updates to the owner's numeric GitHub ID **64593705** through pull requests only. Check that GitHub shows **santiagoflores97** as the sole bypass actor. It requests a fresh [code owner](../.github/CODEOWNERS) review on changes. The owner can bypass this second rule when merging, including for self-authored PRs that GitHub cannot let the author approve. Other collaborators cannot merge even after approval.

Verify both rulesets in GitHub after saving. Check that an ordinary writer cannot merge a test PR, and that a missing status blocks even the owner. Do not test by force-pushing or deleting the branch. Recheck the actor if ownership ever changes.

## Record local verification

The optional template’s required status **Papeleo / local checks** is a manual record of local results. It consumes no Actions minutes. Review the diff first. Run the [relevant tests](../CONTRIBUTING.md#test-what-changed) for the exact PR head in an isolated environment without credentials or access to personal files. Record the commands and results in the PR. Approve other contributors’ changes only after review.

From a separate trusted terminal, substitute the PR number and the full commit ID you tested. This command posts a success status only if the current open PR still targets main and its head matches. It does not merge anything.

```sh
pr=123
tested=REPLACE_WITH_FULL_TESTED_COMMIT_ID
repo=repos/santiagoflores97/papeleo
head=$(gh api "$repo/pulls/$pr" --jq 'select(.state=="open" and .base.ref=="main") | .head.sha') &&
  test -n "$head" && test "$tested" = "$head" &&
  gh api "$repo/statuses/$tested" --method POST -f state=success \
    -f context='Papeleo / local checks' -f description='Reviewed and tested locally'
```

Anyone with status-writing permission can post a status. Verify its author, results and commit before merging. The owner-only update rule provides the access control. Recheck the new commit after any push.
