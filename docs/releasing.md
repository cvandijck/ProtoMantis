# Versioning and releasing

## Versioning

The version comes from git tags through setuptools-scm; there is no version number in the source.

- A commit tagged `vX.Y.Z` is version `X.Y.Z`. A tag `v0.2.0-rc.1` becomes PEP 440 `0.2.0rc1`.
- Any other commit gets a dev version such as `0.1.dev137+ge19ea28c0`.
- One tag versions the package, the wheel and the Docker image together.

`uv sync` and `uv build` write the version into `src/protomantis/_version.py` (gitignored); `make version` prints it. Without the file, and in a checkout without git history, `protomantis.__version__` is `0.0.0+unknown`. A CI checkout that needs the version uses `fetch-depth: 0`, so the tags are there. The Docker build context has no `.git`, so `make build-docker` passes the version in as the `VERSION` build argument.

### Choosing the next version

Follow [Semantic Versioning](https://semver.org/) from `1.0.0` on:

| Change since the last release | Bump | Example |
| --- | --- | --- |
| Breaking: removed or changed behavior, API or file format that existing users rely on | major | `1.4.2` → `2.0.0` |
| New feature, backwards compatible | minor | `1.4.2` → `1.5.0` |
| Bug fix only | patch | `1.4.2` → `1.4.3` |

Before `1.0.0`, the major version stays `0`: a breaking change or a new feature bumps the minor version, and a fix bumps the patch version (`0.3.1` → `0.4.0` or `0.3.2`). `1.0.0` is reserved for the first stable public release; don't tag it before then.

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), which map onto the table: `fix` is a patch, `feat` a minor and `!` (breaking) a major bump. The CHANGELOG is still written by hand for users. A release whose `## [Unreleased]` section has a **Breaking:** entry needs at least a minor bump before `1.0.0`, and a major one from then on.

Release candidates take the version they lead up to: `v0.4.0-rc.1`, `v0.4.0-rc.2`, then `v0.4.0`.

## Releasing

A release is a `v*` tag on a commit on `main`. Pushing the tag is the approval: the **Release** workflow (`.github/workflows/release.yaml`) then runs without waiting for anyone.

1. Pick the version with the rules in "Choosing the next version" above.
2. In a PR, rename `## [Unreleased]` in `CHANGELOG.md` to `## [X.Y.Z] - YYYY-MM-DD`, drop its empty subsections, start a new `## [Unreleased]` from the template above it, and update the version links at the end of the file. Merge it.
3. Tag the merge commit on `main`, either way:
   - **From GitHub** (also from the mobile app): Actions → **Tag release** → Run workflow, on `main`, with the version (`0.1.0`, no `v`). It checks the CHANGELOG section and that the tag is new, tags the head of `main`, and starts the **Release** workflow on the tag.
   - **From a clone:**

     ```bash
     git checkout main && git pull
     git tag -a v0.1.0 -m "ProtoMantis 0.1.0"
     git push origin v0.1.0
     ```

   Running **Tag release** tags whatever is at the head of `main`, so run it right after merging the release PR.
4. Once the **Release** workflow has succeeded, close the version's milestone (Issues → Milestones → Close, or `gh api -X PATCH repos/{owner}/{repo}/milestones/<number> -f state=closed`). The next milestone becomes the current one.

If the `pypi` job fails because PyPI doesn't accept the publisher, fix the setup (see "One-time setup on PyPI" below) and choose **Re-run failed jobs** on the workflow run: it goes on with the same files.

If the **Release** workflow fails before it publishes anything, fix the cause on `main`, delete the tag and run **Tag release** again with the same version. Once anything is published, release a patch version with the fix or the revert instead; don't move or delete a published version tag. A cloud session can't delete a tag; the owner does it on the tags page.

For a release candidate, tag `vX.Y.Z-rc.N` instead. It uses the `## [X.Y.Z]` section as its notes, so step 2 is the same; the final `vX.Y.Z` tag later reuses that section.

What the workflow does, in order; a failing step stops everything after it:

| Job | What it does |
| --- | --- |
| `changelog` | Fails unless the tag points at a commit on `main` and `CHANGELOG.md` has a non-empty `## [X.Y.Z]` section (`scripts/changelog_section.py`). Runs before anything is built. |
| `checks` | Pre-commit and the full test suite, slow tests included. |
| `build` | The wheel and the sdist, built once from the tag. |
| `image` | Builds the Docker image, opens the app from it in a browser, and pushes that same image to `ghcr.io/cvandijck/protomantis` and to `christophevd/protomantis` on Docker Hub, as `X.Y.Z`, and as `latest` unless it is an `-rc` tag. On Docker Hub also as `main`, when the tag is still the head of `main`. |
| `pypi` | Uploads that wheel and sdist to [PyPI](https://pypi.org/project/protomantis/). An `-rc` tag becomes a prerelease there, which `pip` and `uv` skip unless asked for it. A version on PyPI can't be replaced, also not after deleting it. |
| `github-release` | A GitHub release named "ProtoMantis X.Y.Z" with the CHANGELOG section as notes and the wheel and sdist attached; a prerelease for `-rc` tags. |

## The image for staging

`christophevd/protomantis:main` on Docker Hub is the image of `main`, for a staging server to follow. The **Docker** workflow (`.github/workflows/docker.yaml`) builds, tests and pushes it every night that `main` changed. To have it right away, run that workflow by hand on `main`: Actions → **Docker** → Run workflow. GitHub's registry gets releases only.

## One-time setup on PyPI

Do this before the first release; without it the `pypi` job fails, after the image is pushed.

1. Create an account on [pypi.org](https://pypi.org/account/register/), confirm its email address and turn on two-factor authentication.
2. In the account's sidebar, open [Publishing](https://pypi.org/manage/account/publishing/) and add a pending publisher for GitHub with these values:

   | Field | Value |
   | --- | --- |
   | PyPI Project Name | `protomantis` |
   | Owner | `cvandijck` |
   | Repository name | `ProtoMantis` |
   | Workflow name | `release.yaml` |
   | Environment name | `pypi` |

The first release creates the project on PyPI and turns the pending publisher into a normal one. Until then the name is not reserved. Renaming the repository, the workflow file or the environment means changing the publisher too.

## One-time setup on Docker Hub

Without it, the nightly **Docker** run fails, and a release fails in its `image` job, before anything is published.

1. On [Docker Hub](https://hub.docker.com/repository/create), create the repository `protomantis` under `christophevd`, with visibility **Public**. A repository that the first push creates may end up private.
2. Create a [personal access token](https://app.docker.com/settings/personal-access-tokens) with **Read & Write** access.
3. Add two [repository secrets on GitHub](https://github.com/cvandijck/protomantis/settings/secrets/actions): `DOCKERHUB_USERNAME`, which is `christophevd`, and `DOCKERHUB_TOKEN`, the token.

A token can expire. The `image` job then fails at its login: replace the secret and choose **Re-run failed jobs**.

## One-time setup on GitHub

- **Ruleset on `main`**: require a pull request and the `checks` status check (from the CI workflow), and block force pushes. Don't require the Docker workflow's `image` check: it runs only when the image's files change.
- **Package visibility**: GitHub may keep a new package private. After the first release, open the `protomantis` package's settings and set it to public, so that `docker pull` works without a login.
- **Labels** used by `docs/agents/issue-tracker.md`: `bug`, `enhancement`, `chore`, `documentation`, `needs-refinement`, `ready`, `blocked`, `priority:high`, `priority:medium`, `priority:low`, `on-hold`, `wayfinder:map`.
- **Tag protection** (optional): a ruleset on `v*` tags so only maintainers can push them, since a tag releases.
