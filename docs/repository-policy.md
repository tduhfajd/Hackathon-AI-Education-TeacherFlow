# Repository Policy

## Main branch protection

`main` is a protected branch. Direct pushes to `main` are disabled for everyone.

All changes must go through a branch and be integrated into `main` by merge
request. Maintainers may merge approved merge requests, but they should not push
commits directly to `main`.

Current GitLab protected branch settings:

- Branch: `main`
- Allowed to push: `No one`
- Allowed to merge: `Maintainers`
- CI runner tags required by this repo: `docker, teacherflow`
