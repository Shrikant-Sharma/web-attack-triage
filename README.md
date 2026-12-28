# Web Attack Triage

This project ranks web requests for an analyst to review. It reads logs and cannot block traffic.

See the [date split](results/split.md), [model evaluation and limitations](results/model.md) and [reproduction instructions](docs/evaluation.md).

The [project brief](BRIEF.md) describes the planned work. See [decisions](DECISIONS.md) and [prompt history](PROMPTS.md).

Create a Python environment and install the packages in [model/requirements.txt](model/requirements.txt). In `app/`, run `npm ci` and `npm run check` to check the chat scaffold. It has no scoring or remote AI connection yet.

The Worker is adapted from [Cloudflare’s Agents starter](https://github.com/cloudflare/agents-starter) under its [MIT license](app/LICENSE).
