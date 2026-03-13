"""
Tool definitions for the Proton banking agent.

These tools are exposed to the OpenAI Responses API as function tools and
implemented in `app.agent.tool_executor`.

User profile (full_name, username, account_number, balance, currency)
is injected directly into the system prompt — NO tool call needed for
balance or account info queries.
"""

from typing import Any, Dict, List


TRANSFER_MONEY_DESCRIPTION = """Thực hiện chuyển tiền từ tài khoản của người dùng hiện tại sang một tài khoản khác trong hệ thống Proton Bank.

## Khi nào dùng
- Người dùng yêu cầu chuyển tiền cho ai đó và đã cung cấp đủ: số tài khoản nhận + số tiền.
- Chỉ gọi tool này SAU KHI đã xác nhận lại với người dùng (STK nhận, số tiền, nội dung) và người dùng đồng ý.

## Quy trình an toàn
1. Thu thập đủ thông tin: to_account_number, amount, description.
2. Xác nhận lại với người dùng trước khi gọi tool.
3. Gọi tool — hệ thống tự kiểm tra: tài khoản nhận tồn tại, số dư đủ, không chuyển cho chính mình.
4. Trả kết quả cho người dùng (thành công hoặc lỗi).

## Trả về
- Thành công: transaction_id, from_account_number, to_account_number, to_full_name (tên chủ TK nhận), amount, description, status, created_at.
- Thất bại: error message (VD: "Insufficient balance", "Destination account not found").

## Lưu ý
- KHÔNG BAO GIỜ gọi tool này mà chưa xác nhận với người dùng.
- Số tiền phải > 0 và đơn vị là VND.
- Nếu thiếu thông tin, hỏi lại người dùng thay vì đoán."""

GET_TRANSACTION_HISTORY_DESCRIPTION = """Lấy danh sách các giao dịch gần đây liên quan đến tài khoản của người dùng hiện tại (cả giao dịch gửi đi và nhận về).

## Khi nào dùng
- Người dùng hỏi lịch sử giao dịch, sao kê, các giao dịch gần đây.
- Người dùng muốn kiểm tra một giao dịch cụ thể (VD: "tôi đã chuyển cho ai hôm qua?").
- Sau khi chuyển tiền thành công, nếu người dùng muốn xác nhận lại.

## Trả về
Mảng các giao dịch, mỗi giao dịch gồm: id, type (transfer/deposit/withdrawal), from_account_id, to_account_id, amount, description, status (pending/success/failed), created_at.
Sắp xếp theo thời gian mới nhất trước.

## Lưu ý
- Mặc định trả về 10 giao dịch gần nhất. Dùng tham số limit để điều chỉnh.
- Nếu người dùng hỏi chung chung ("xem giao dịch"), dùng mặc định limit=10, không cần hỏi lại."""

SEARCH_FAQ_DESCRIPTION = """Tìm kiếm câu trả lời trong cơ sở dữ liệu FAQ (câu hỏi thường gặp) của Proton Bank bằng semantic search.

## Khi nào dùng
- Người dùng hỏi về chính sách, quy định, tính năng, hướng dẫn sử dụng ngân hàng số.
- Các chủ đề thường gặp: mở tài khoản, phí giao dịch, hạn mức chuyển tiền, bảo mật, OTP, thẻ, lãi suất, v.v.
- Khi bạn không chắc chắn câu trả lời — LUÔN tìm FAQ trước, không tự bịa thông tin.

## Khi KHÔNG dùng
- Câu hỏi về số dư, thông tin tài khoản → đã có sẵn trong context, trả lời ngay.
- Yêu cầu thực hiện hành động (chuyển tiền, xem lịch sử) → dùng tool tương ứng.

## Trả về
Mảng tối đa 5 kết quả, mỗi kết quả gồm: id, question, answer, score (độ tương đồng 0-1).
Kết quả có score cao nhất là phù hợp nhất. Chỉ sử dụng kết quả có score đủ cao (> 0.3) để trả lời.

## Lưu ý
- Query nên là câu hỏi tự nhiên hoặc từ khóa liên quan, KHÔNG cần format đặc biệt.
- Nếu không tìm thấy FAQ phù hợp (score thấp), thông báo người dùng và đề nghị liên hệ hotline."""

LIST_CONTACTS_DESCRIPTION = """Lấy danh sách người nhận đã lưu (danh bạ thụ hưởng) của người dùng hiện tại.

## Khi nào dùng
- Người dùng muốn xem danh bạ người nhận đã lưu.
- Người dùng muốn chuyển tiền nhưng không nhớ số tài khoản → gợi ý xem danh bạ.
- Người dùng nhắc đến tên/nickname người nhận → dùng tool này để tra cứu STK tương ứng, sau đó chuyển tiền bằng `transfer_money`.

## Trả về
Mảng các contact, mỗi contact gồm:
- id
- nickname: Tên gợi nhớ do người dùng đặt (có thể trống).
- contact_user_id: ID người dùng thụ hưởng trong hệ thống.
- contact_username: Username đăng nhập của người thụ hưởng.
- contact_full_name: Họ tên đầy đủ của người thụ hưởng.
- contact_account_number: Số tài khoản thụ hưởng (dùng trực tiếp cho `to_account_number` khi gọi `transfer_money`).
- created_at: Thời điểm thêm vào danh bạ.

## Lưu ý
- Nếu danh bạ trống, thông báo cho người dùng biết và hướng dẫn họ thêm qua giao diện ứng dụng.
- Khi người dùng nói "chuyển cho Minh" mà không có STK, hãy dùng tool này để tìm contact tên Minh, sau đó dùng `contact_account_number` để gọi `transfer_money`."""


def get_agent_tools() -> List[Dict[str, Any]]:
    """Return the list of function tools for the Proton banking agent."""

    return [
        {
            "type": "function",
            "name": "transfer_money",
            "description": TRANSFER_MONEY_DESCRIPTION,
            "parameters": {
                "type": "object",
                "properties": {
                    "to_account_number": {
                        "type": "string",
                        "description": "Số tài khoản người nhận (10 chữ số). Phải là tài khoản hợp lệ trong hệ thống Proton Bank.",
                    },
                    "amount": {
                        "type": "number",
                        "description": "Số tiền cần chuyển, đơn vị VND. Phải là số dương và không vượt quá số dư hiện tại của người dùng.",
                    },
                    "description": {
                        "type": "string",
                        "description": "Nội dung chuyển tiền hiển thị trên biên lai giao dịch cho cả người gửi và người nhận. VD: 'Thanh toán tiền ăn', 'Trả nợ tháng 3'.",
                    },
                },
                "required": ["to_account_number", "amount"],
            },
        },
        {
            "type": "function",
            "name": "get_transaction_history",
            "description": GET_TRANSACTION_HISTORY_DESCRIPTION,
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Số lượng giao dịch cần lấy. Mặc định 10, tối đa 50. Dùng giá trị nhỏ (3-5) khi người dùng hỏi 'vài giao dịch gần đây', giá trị lớn hơn khi cần xem kỹ.",
                    }
                },
                "required": [],
            },
        },
        {
            "type": "function",
            "name": "search_faq",
            "description": SEARCH_FAQ_DESCRIPTION,
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Câu hỏi hoặc từ khóa để tìm kiếm trong FAQ. Nên dùng ngôn ngữ tự nhiên để semantic search hoạt động tốt nhất. VD: 'hạn mức chuyển tiền một ngày', 'cách đổi mã PIN', 'phí duy trì tài khoản'.",
                    }
                },
                "required": ["query"],
            },
        },
        {
            "type": "function",
            "name": "list_contacts",
            "description": LIST_CONTACTS_DESCRIPTION,
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    ]


AGENT_TOOLS: List[Dict[str, Any]] = get_agent_tools()
