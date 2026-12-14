# Korail/SRT Receipt Provider Notes

This public note intentionally avoids listing internal Korail mobile URLs, endpoint names, request fields, or captured parameters.

## Scope

- SRT: automate the public purchase-history/receipt page where account login and additional verification are permitted by the user.
- KTX/Korail: install the `ktx-booking` skill first, point `KGOV_KORAIL_CONNECTOR` to a local receipt connector that uses that skill's helper, then save a KorailTalk-style receipt PNG and redacted JSON.

## Public boundary

Do not publish:

- Internal mobile endpoint URLs
- Endpoint class names
- Request parameter names
- Captured request/response payloads
- Ticket tokens, card numbers, approval numbers, account identifiers, or authentication material

The public repository may document the workflow shape and connector contract, but not Korail internal endpoint/request details. The expected private connector should reuse the helper shipped with the `ktx-booking` skill.

## Connector contract

A Korail local connector should normally import or otherwise reuse the `ktx-booking` skill helper. It should:

1. Authenticate using local account configuration.
2. Query the requested date range.
3. Select the requested row index.
4. Save a redacted JSON file and a KorailTalk-style PNG file.
5. Print a JSON summary to stdout.

Expected stdout shape:

```json
{
  "provider": "korail-app-api",
  "range": { "startDate": "YYYY-MM-DD", "endDate": "YYYY-MM-DD" },
  "rowIndex": 1,
  "output": {
    "jsonPath": "outputs/receipts/YYYY-MM/example.json",
    "pngPath": "outputs/receipts/YYYY-MM/example.png",
    "imageSource": "local-connector"
  },
  "status": "receipt_saved"
}
```

The public repository includes `scripts/korail_receipt_connector.py` as the default Korail receipt connector. It reuses the installed `ktx-booking` helper, queries Korail purchase-history receipt data, saves redacted JSON, and renders a KorailTalk-style PNG when `--render-local` is enabled.

Check the bundled connector first:

```powershell
Test-Path .\skills\transport-receipt-collector\scripts\korail_receipt_connector.py
python .\skills\transport-receipt-collector\scripts\korail_receipt_connector.py --help
```

`KGOV_KORAIL_CONNECTOR` is optional. Use it only when you want to override the bundled connector with a private/custom connector. It must be a Python file path, not a directory path:

```powershell
$env:KGOV_KORAIL_CONNECTOR="C:\Users\<you>\.openclaw\private-connectors\korail_receipt_connector.py"
```

Run the public wrapper from the `k-gov-skills` repository root, where `README.md` and the `skills` directory are visible. If `--output-dir` is relative, use it only after checking the current shell directory, or pass an absolute output path.

## Safety rules

- Stop on CAPTCHA, OTP, extra mobile verification, certificate prompts, payment, cancellation, refund, or account-change flows.
- Keep raw connector responses out of public logs.
- Store only redacted JSON.
- Prefer the official app/site saved image when a filing authority requires exact first-party output.

## SRT notes

SRT support uses the public purchase-history and receipt page flow. If login or verification changes, stop and ask the user to complete the required step manually.

## KTX 응답 변경 대응 (2026-12)

- 구매내역 목록이 `reservation_list` 대신 `pnr_list`로 오고, 열차 필드가 `ticket_list[0]` 안쪽(`jrn_info`·`trainMap`)으로 옮겨진 응답도 읽는다.
- 영수증 조회(`ReceiptInfo`)가 거절되면(예: `ERZ800027`) `--render-local`일 때만 승차권 상세(`SelTicketInfo`)의 승인번호·승인일시·결제방식·금액으로 영수증 이미지를 만든다. 이때 `imageSource`는 `local-render-from-SelTicketInfo`다.
- 상세에는 카드번호가 없다. **카드번호는 사용자가 직접 입력하거나 비워 둔다.** 에이전트가 예전 영수증·카드 끝자리·추측으로 채우지 않는다. 사용자가 자기 카드를 확인하고 가린 형식(예: `12345678****1234`)으로 계정 파일이나 환경변수 `KSKILL_KTX_RECEIPT_CARD_DISPLAY`에 넣었을 때만 영수증에 들어간다. 코드에는 카드번호를 넣지 않는다.
- 값이 없으면 카드번호 줄을 비우고 `imageSource` 끝에 `-no-card-no`를 붙인다. 이 상태로 사용자에게 "카드번호 줄이 비었다"고 알리고, 직접 입력할지 비워 둘지 묻는다. 재구성 이미지는 공식 저장 이미지로 소개하지 않는다.
