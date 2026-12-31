#!/usr/bin/env bash
# Publish the version in thai-saver/SKILL.md, unless it already has a release. A beta is replaced when its tag has been moved to this commit.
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

case $(status "releases/tags/$tag") in
  200)
    # A released version is left alone, but for a beta whose tag the owner has moved to this very commit: that asks for its file and text to be replaced.
    at=$(gh api "repos/$GITHUB_REPOSITORY/git/ref/tags/$tag" --jq .object.sha)
    pre=$(gh api "repos/$GITHUB_REPOSITORY/releases/tags/$tag" --jq .prerelease)
    if [[ $version != *-beta || $pre != true || $at != "$GITHUB_SHA" ]]; then echo "$tag is already released: nothing to do"; exit 0; fi
    [[ -s $notes ]] || stop "Write the release text in $notes first"
    git archive --format=zip -o "$zip" "$GITHUB_SHA" thai-saver
    sha256sum "$zip"
    gh release upload "$tag" "$zip" --repo "$GITHUB_REPOSITORY" --clobber
    gh release edit "$tag" --repo "$GITHUB_REPOSITORY" --notes-file "$notes" --prerelease --latest=false
    echo "The file and the text of $tag are replaced"; exit 0 ;;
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
