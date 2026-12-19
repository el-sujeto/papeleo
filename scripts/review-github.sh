#!/usr/bin/env bash
# Read-only inventory for the owner. Never request secret values or print variable values.
set -eu
repo=repos/santiagoflores97/papeleo
failed=0
inspect() {
    printf '\n%s\n' "$1"
    if result=$(gh api --hostname github.com --method GET --paginate "$repo/$1" --jq "$2"); then
        printf '%s\n' "$result"
    else
        printf 'UNVERIFIED\n'
        failed=1
    fi
}

inspect 'branches/main' '{protected, sha: .commit.sha}'
inspect 'rules/branches/main' 'map({type, ruleset_id})'
inspect 'rulesets' 'map({name, enforcement, id})'
inspect 'collaborators?per_page=100' 'map({login, role_name})'
inspect 'invitations' 'length'
inspect 'keys' 'map({id, read_only})'
inspect 'hooks' 'map({id, active})'
inspect 'actions/permissions' '{enabled,allowed_actions,sha_pinning_required}'
inspect 'actions/permissions/workflow' '{default_workflow_permissions,can_approve_pull_request_reviews}'
inspect 'actions/permissions/fork-pr-contributor-approval' '.approval_policy'
inspect 'actions/runners' '.total_count'
inspect 'actions/secrets' '.total_count'
inspect 'actions/variables?per_page=100' '[.variables[] | select(.name=="PAPERWORK_SIGN_RELEASES") | {signing_enabled:(.value=="true")}]'
inspect 'environments' '.environments | map({name, protections: [.protection_rules[]?.type]})'
if environments=$(gh api --hostname github.com --method GET --paginate "$repo/environments" --jq '.environments[].name | @uri'); then
    while IFS= read -r name; do
        [ -n "$name" ] || continue
        inspect "environments/$name/secrets" '.total_count'
        inspect "environments/$name/variables" '.total_count'
    done <<< "$environments"
else
    failed=1
fi
inspect 'actions/artifacts?per_page=100' '[.artifacts[] | select(.expired==false)] | length'
inspect 'releases' 'map({tag_name, draft, files: (.assets|length)})'
inspect 'private-vulnerability-reporting' '.enabled'
exit "$failed"
