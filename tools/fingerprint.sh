#!/usr/bin/env bash
# Prints what the site data depends on: the decomp repos' latest commits, every pull request head of the fork,
# the newest change to any issue (claims and their comments) and to any pull request, and the hour
# (claims run out by the clock). The site workflow rebuilds when this text changes; watch.yml checks it often.
# Needs GH_TOKEN (any token; the workflow's own is fine). Each line is optional: a failed lookup prints a fixed word.
SITE_REPO=${SITE_REPO:-SLADJANDROO/tagforce-decomp}
UPSTREAM=${UPSTREAM:-Artknighty/tagforcerecomp-preview}
FORK=${FORK:-SLADJANDROO/tagforcerecomp-preview}
for r in "$UPSTREAM" "$FORK"; do
  echo "$r $(git ls-remote "https://github.com/$r.git" HEAD 2>/dev/null | cut -f1)"
done
git ls-remote "https://github.com/$FORK.git" 'refs/pull/*/head' 2>/dev/null | awk '{print $2" "$1}' | sort
echo "issues $(gh api "repos/$SITE_REPO/issues?state=all&sort=updated&direction=desc&per_page=1" --jq '.[0].updated_at' 2>/dev/null || echo unknown)"
echo "pulls $(gh api "repos/$FORK/pulls?state=all&sort=updated&direction=desc&per_page=1" --jq '.[0].updated_at' 2>/dev/null || echo unknown)"
echo "hour $(date -u +%Y-%m-%dT%H)"
