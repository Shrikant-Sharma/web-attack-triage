# Data

Nothing downloaded is in this repository. `python model/get_data.py` fetches every file and checks it against a fixed checksum.

| Source | What it holds | Used for | License |
|---|---|---|---|
| [openappsec WAF comparison](https://github.com/openappsec/waf-comparison-project), `legitimate.zip` | 1,040,242 requests, recorded while people used real websites | ordinary requests: training, the three lines, the test | Apache 2.0 |
| [SR-BH 2020, corrected edition](https://huggingface.co/datasets/mattebit/SR-BH2020-fix) | requests to an open WordPress server in July 2020, most of them from a scanner | attack strings of the first day and a half (training), the later days (test) | CC0 1.0 |
| [HttpParamsDataset](https://github.com/Morzeux/HttpParamsDataset) | attack values made with sqlmap, XSSYA, Vega and FuzzDB | attack strings: training | MIT |
| [OWASP Core Rule Set](https://github.com/coreruleset/coreruleset) | the attack tests of its own rules, two lists of sensitive files | attack strings: training | Apache 2.0 |
| [SecLists](https://github.com/danielmiessler/SecLists), `quickhits.txt` | addresses that scanners ask for | attack strings: training | MIT |
| [`model/probes.txt`](../model/probes.txt) | 68 addresses of known holes, written down for this project with Claude, from public advisories | attack strings: training | as this repository |
| [Elastic examples](https://github.com/elastic/examples), `apache_logs` | 10,000 lines of a small site's log | ordinary requests: training, 1,461 texts after probes are left out | Apache 2.0 |
| openappsec WAF comparison, `malicious.zip` | attack strings of mgm's [WAF Payload Collection](https://github.com/mgm-sp/WAF-Payload-Collection) | a test that helped to choose between versions, never training | mixed, mostly MIT |
| [CSIC 2010](https://github.com/msudol/Web-Application-Attack-Datasets) | a made-up shop with generated traffic | the same | unclear, totals only |
| [secrepo.com](https://www.secrepo.com/self.logs/) by Mike Sconzo | the site's own access log, four days of each month of 2026 | two of the days as above, the other two for the last look and the check against a rule | CC BY 4.0 |
| [GoTestWAF](https://github.com/wallarm/gotestwaf) by Wallarm | attack strings, and ordinary sentences that read like attacks | the last look | MIT |
| [ECML/PKDD 2007](https://github.com/msudol/Web-Application-Attack-Datasets) | a contest set of generated requests | the last look | unclear, totals only |

## From a request to a text

The score reads only what a stranger can write into a request, in one line:

1. path and query, without the site's name
2. the body
3. header values that hold an odd sign, such as `<`, `'`, a backslash, `${`, `../` or a line break. A cookie header is looked at piece by piece. Host, authorization and a few technical headers are never read.

Percent signs are decoded twice, `+` becomes a space, runs of white space become one space, a line break inside an address or a header becomes `␤`, and everything is lower case and at most 4,000 characters long. The method, the ordinary browser name, the time, the addresses and the answer are not in it. [`model/request_text.py`](../model/request_text.py) and [`app/src/read.ts`](../app/src/read.ts) hold the same rules, and a test compares them on 1,000 made-up requests.

## The training examples

- **Ordinary requests.** At most 300 different ones for each website. A website is in one part only: 140,830 requests of 1,833 websites for training, 48,460 of 610 for the three lines, 48,401 of 620 for the test. Digits are ignored when two requests are compared. Training adds the harmless pages of the scanned site (twice), the lines of the small log (four times), and 1 in 40 requests again under a back-office folder such as `/admin`, because the recordings are of visitors only.
- **Attacks.** For each ordinary request, the script draws a source using the fixed shares in [`model/attacks.py`](../model/attacks.py), then a group, then a string. File names and probe addresses have their own placement rules. For the other sources, the script tries a different spelling with 30% probability. The spelling can stay the same. The script chooses a query value, path, form field or header and tries again if the string is absent from the resulting text.
- **Ordinary values in the same places.** The script first draws a training website, then a value from its normalized request texts. These values come from query strings and can include later form fields. Ordinary values and most attack strings use the same placement routine. It draws the position and any surrounding fields separately for each example, so both classes can contain those fields.
- **The scanner's strings.** The scanner put the same strings into every page. The longest start and the longest end that a harmless request also has are cut away. What is left counts when it stood in at least five places. 182 strings remain.
- **Windows.** A request is read in windows of 60 characters. Training sees up to three windows of each ordinary request, the window with the ordinary value and the window with the attack string.
- **Hard cases.** After the first fit, the ordinary requests of the training websites are scored, and the worst 5% are added as further harmless examples. This is done twice.

## SR-BH 2020 in detail

We use only [the corrected CSV](https://huggingface.co/datasets/mattebit/SR-BH2020-fix/blob/main/data_capec_multilabel_fix.csv) under [CC0 1.0](https://huggingface.co/datasets/mattebit/SR-BH2020-fix). The original [SR-BH 2020 release](https://doi.org/10.7910/DVN/OGOIXX) is excluded. The dataset viewer combines both editions.

The checked CSV has 907,815 records and 38 columns. Of these records, 2 lack a timestamp, method and target. We also exclude 362 requests with the exact, case-sensitive raw User-Agent `http://www.useragentstring.com/Firefox25.0_id_19710.php` before normalization. The author identified this value as a source of spurious attack labels on ordinary page requests. We exclude matches throughout the file without relabeling them.

November 1 contains 4,666 records, of which 2,920 match July 17 to the second and source port. Of these, 2,919 match every field except the date. One also differs in content type, body and labels. To avoid testing on replayed traffic we exclude the whole date. Six of those records had already been removed by the user-agent filter, so November accounts for 4,660 additional exclusions.

The remaining 902,791 span 13 calendar dates. See [the split](../results/split.md).

The normal indicator is the binary label. A zero means attack. The corrected file includes 125,641 labeled attacks without a CAPEC subtype. Multiple types can apply. [The authors](https://huggingface.co/datasets/mattebit/SR-BH2020-fix#relabeling-details) warn that automated corrections may also flag harmless requests.

### Columns in file order

- `timestamp`
- `src_ip`
- `src_port`
- `dst_ip`
- `dst_port`
- `request_http_method`
- `request_http_request`
- `request_http_protocol`
- `request_user_agent`
- `request_referer`
- `request_host`
- `request_origin`
- `request_cookie`
- `request_content_type`
- `request_accept`
- `request_accept_language`
- `request_accept_encoding`
- `request_do_not_track`
- `request_connection`
- `request_body`
- `response_http_protocol`
- `response_http_status_code`
- `response_http_status_message`
- `response_content_length`
- `000 - Normal`
- `272 - Protocol Manipulation`
- `242 - Code Injection`
- `88 - OS Command Injection`
- `126 - Path Traversal`
- `66 - SQL Injection`
- `16 - Dictionary-based Password Attack`
- `310 - Scanning for Vulnerable Software`
- `153 - Input Data Manipulation`
- `248 - Command Injection`
- `274 - HTTP Verb Tampering`
- `194 - Fake the Source of Data`
- `34 - HTTP Response Splitting`
- `33 - HTTP Request Smuggling`
