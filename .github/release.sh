#!/usr/bin/env bash
# Publish the version in thai-saver/SKILL.md, unless it already has a release.
# Runs in the job `release` of check.yml; needs GH_TOKEN, GITHUB_REPOSITORY and GITHUB_SHA.
set -euo pipefail
stop() { echo "::error::$*"; exit 1; }

if grep -Eq '^  version: "[0-9.]+-dev"' thai-saver/SKILL.md; then echo "A version still being worked on: nothing is released"; exit 0; fi
version=$(sed -n 's/^  version: "\([0-9][0-9.]*\(-beta\)\{0,1\}\)"[[:space:]]*$/\1/p' thai-saver/SKILL.md)
[[ $version =~ ^[0-9]+(\.[0-9]+)+(-beta)?$ ]] || stop "No version like 1.3 or 1.3-beta in thai-saver/SKILL.md (read: '$version')"
tag=demo-$version
# a beta is a prerelease: releases/latest stays on the last full version
if [[ $version == *-beta ]]; then kind=(--prerelease --latest=false) name="${version%-beta} รุ่นทดลอง (beta)"; else kind=(--latest) name=$version; fi
zip=thai-saver-demo-$version.zip
notes=.github/releases/$version.md

# the status code tells "there is none" (404) from "could not ask"
status() { gh api -i "repos/$GITHUB_REPOSITORY/$1" 2>/dev/null | sed -n '1s/^[^ ]* \([0-9]*\).*/\1/p' || true; }

# A released version is replaced only when .github/releases/VERSION.replaces names, on one line, the sha256 of the very zip that is out
# and the commit its tag stands on, and that commit is kept in the branch backup/TAG-COMMIT. Once replaced, the sha256 no longer fits, so it happens once.
again() {
  local old="" commit="" live new
  [[ -s .github/releases/$version.replaces ]] && read -r old commit < ".github/releases/$version.replaces" || true
  [[ $old =~ ^[0-9a-f]{64}$ && $commit =~ ^[0-9a-f]{40}$ ]] || { echo "$tag is already released: nothing to do"; exit 0; }
  live=$(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$tag" --jq ".assets[] | select(.name == \"$zip\") | .digest")
  # no zip at all: a replacement that stopped half way, go on with it
  if [[ -n $live && $live != "sha256:$old" ]]; then echo "$tag is already released, and its zip is not the one to replace: nothing to do"; exit 0; fi
  [[ $(gh api "repos/$GITHUB_REPOSITORY/git/ref/heads/backup/$tag-${commit:0:7}" --jq .object.sha) == "$commit" ]] || stop "Keep the old version in the branch backup/$tag-${commit:0:7} first"
  [[ $(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha) == "$GITHUB_SHA" ]] || { echo "main has moved on: its own run replaces $tag"; exit 0; }
  [[ -s $notes ]] || stop "Write the release text in $notes first"
  git archive --format=zip -o "$zip" "$GITHUB_SHA" thai-saver
  new=$(sha256sum "$zip" | cut -d' ' -f1)
  gh api -X PATCH "repos/$GITHUB_REPOSITORY/git/refs/tags/$tag" -f sha="$GITHUB_SHA" -F force=true --jq .object.sha
  gh release edit "$tag" --repo "$GITHUB_REPOSITORY" --title "thai saver Demo $name" --notes-file "$notes"
  gh release upload "$tag" "$zip" --repo "$GITHUB_REPOSITORY" --clobber  # last: until the zip is new, a second run starts over
  live=$(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$tag" --jq ".assets[] | select(.name == \"$zip\") | .digest")
  [[ $live == "sha256:$new" ]] || stop "The zip of $tag is $live, not sha256:$new"
  echo "$tag replaced: $new"; exit 0
}

case $(status "releases/tags/$tag") in
  200) again ;;
  404) ;;
  *) stop "Could not ask GitHub whether $tag is released" ;;
esac
case $(status "git/ref/tags/$tag") in
  404) ;;
  200) stop "The tag $tag exists without a release. Look at it by hand; it is not moved" ;;
  *) stop "Could not ask GitHub whether the tag $tag exists" ;;
esac

head=$(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha)
if [[ $head != "$GITHUB_SHA" ]]; then
  echo "main has moved on to $head: its own run releases $tag"; exit 0
fi
[[ -s $notes ]] || stop "Write the release text in $notes first"

git archive --format=zip -o "$zip" "$GITHUB_SHA" thai-saver
sha256sum "$zip"
gh release create "$tag" "$zip" --repo "$GITHUB_REPOSITORY" --target "$GITHUB_SHA" \
  --title "thai saver Demo $name" --notes-file "$notes" "${kind[@]}"
