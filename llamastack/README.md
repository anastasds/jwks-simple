# LLamaStack Access Control Configuration

Note the `auth` block at the end of `run.yaml`. Follow [the main README](../README.md) for obtaining a token. Replace `permit` with `forbid` in the `run.yaml` to see that user `alice@example.com` is no longer given access to register a new model via the command shown in `test.sh`.