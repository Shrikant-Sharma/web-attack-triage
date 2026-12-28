# Web Attack Triage

This project ranks web requests for an analyst to review. It reads logs and cannot block traffic.

See the [date split](results/split.md), [model evaluation](results/model.md), [Python and Worker comparison](results/parity.md), [local timing](results/speed.md) and [reproduction instructions](docs/evaluation.md).

The [project brief](BRIEF.md) describes the planned work. See [decisions](DECISIONS.md) and [prompt history](PROMPTS.md).

Create a Python environment and install the packages in [model/requirements.txt](model/requirements.txt). In `app/`, run `npm ci`, `npm test` and `npm run check`. Run `npm run dev`, open the local address, choose **Try an example** and select **Analyze requests**. The default local preview uses fixed explanations based on the highlighted text.

See [local triage and testing](docs/triage.md) for live inference and limits, and [the explanation checks](results/injection.md) for failures on synthetic logs.

The Worker is adapted from [Cloudflare’s Agents starter](https://github.com/cloudflare/agents-starter) under its [MIT license](app/LICENSE).
