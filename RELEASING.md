# Release checklist

Confirm package name availability and ownership on PyPI. Configure a pending trusted publisher at https://pypi.org/manage/account/publishing/ with project sfx-skill, owner kashyaprishabh2004-source, repository SFX-skill, workflow package.yml, environment pypi. Configure environment protection in GitHub where supported. Review source rights, dependency terms, and successful regression and package tests. Package excludes audio and model weights. In Actions select Python package build, Run workflow on main, and explicitly enable publish only after approval. The publish job depends on package validation. Verify the resulting PyPI page and install in a clean environment. Never reuse a published version. No publication has been performed by this preparation.

## Distribution checks

The package workflow installs the wheel and source archive in separate virtual environments. Each must mix a generated 200 ms tone at 400 ms into a silent one-second video. The test checks the decoded stem and final audio timing within 20 ms, duration, and output streams. It also checks the wheel's edit dependencies and CLI help. This covers manual mixing on Linux. Verify optional models and real footage separately before making quality claims.
