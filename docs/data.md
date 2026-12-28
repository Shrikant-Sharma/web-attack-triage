# Request data

## SR-BH 2020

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

## Request representation

Start with method, a space and path with query. Strip any absolute URL authority. Add nonempty headers in this order on separate lines, using the HTTP header name followed by a colon and a space.

User-Agent, Referer, Origin, Cookie, Content-Type, Accept, Accept-Language, Accept-Encoding, DNT and Connection.

Separate a nonempty body with a blank line. Percent-decode twice as UTF-8, preserve plus signs, then lowercase. For grouping only, replace each decimal digit with a zero. Distinct requests are stored once locally, with a separate index retaining the label and group for every occurrence. No timestamp, network metadata, Host, response or label is a feature.

## CSIC 2010

The [public archive](https://github.com/msudol/Web-Application-Attack-Datasets/tree/master/OriginalDataSets/csic_2010) provides both test files without sign-in. We use its {FILES["normalTrafficTest.txt"][1]:,} normal requests and {FILES["anomalousTrafficTest.txt"][1]:,} anomalous requests only for a separate evaluation. The anomalous class can include malformed traffic. Redistribution rights are unclear, so only aggregates are reported.

The downloader verifies each file's SHA-256 and record count. Keep all inputs and request-level files local.
