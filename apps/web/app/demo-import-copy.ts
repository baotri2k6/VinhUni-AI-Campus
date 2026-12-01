export const importCopy = {
  en: {
    title: "Import student accounts", template: "Download CSV template", file: "UTF-8 CSV file",
    preview: "Preview CSV", confirm: "Confirm import", issue: "Issue activation link",
    ready: "Ready to create", existing: "Already exists", rejected: "Rejected", created: "Created",
    invalid_csv: "Choose a valid UTF-8 CSV file.", invalid_header: "Use the student_id,email header.",
    empty_csv: "The file has no student rows.", file_too_large: "The file must be 128 KiB or smaller.",
    too_many_rows: "The file must contain at most 200 student rows.",
    invalid_row: "Provide a valid student ID and email.", duplicate_row: "An identifier is repeated in this file.",
    identifier_conflict: "The identifiers conflict with an existing account.",
    delivery_unavailable: "Activation delivery is unavailable. Demo link sharing is disabled.",
    pending_account_missing: "This account is no longer pending.",
    link: "Demo activation link", linkHint: "Copy this link now. Reissuing it invalidates the previous link.",
    batch: "Import batch", line: "Line", student: "Student ID", email: "Email", outcome: "Outcome",
    activate: "Activate account", choose: "Choose a password (12–1024 characters)", success: "Account activated.",
    activation_invalid: "This activation link is invalid.", activation_used: "This activation link has already been used.",
    activation_expired: "This activation link has expired.", invalid_request: "Check the link and password length.",
    try_again_later: "Too many attempts. Please wait a minute and try again.",
  },
  vi: {
    title: "Nhập tài khoản sinh viên", template: "Tải mẫu CSV", file: "Tệp CSV UTF-8",
    preview: "Xem trước CSV", confirm: "Xác nhận nhập", issue: "Phát hành link kích hoạt",
    ready: "Có thể tạo", existing: "Đã tồn tại", rejected: "Bị từ chối", created: "Đã tạo",
    invalid_csv: "Hãy chọn tệp CSV UTF-8 hợp lệ.", invalid_header: "Hãy dùng tiêu đề student_id,email.",
    empty_csv: "Tệp không có dòng dữ liệu sinh viên.", file_too_large: "Tệp không được vượt quá 128 KiB.",
    too_many_rows: "Tệp chỉ được chứa tối đa 200 dòng sinh viên.",
    invalid_row: "Hãy cung cấp mã sinh viên và email hợp lệ.", duplicate_row: "Tệp có định danh bị trùng.",
    identifier_conflict: "Định danh xung đột với tài khoản đã có.",
    delivery_unavailable: "Chưa có kênh gửi link kích hoạt. Tính năng chia sẻ link demo đang tắt.",
    pending_account_missing: "Tài khoản này không còn chờ kích hoạt.",
    link: "Link kích hoạt demo", linkHint: "Hãy sao chép link ngay. Phát hành lại sẽ vô hiệu hóa link trước.",
    batch: "Mã đợt nhập", line: "Dòng", student: "Mã sinh viên", email: "Email", outcome: "Kết quả",
    activate: "Kích hoạt tài khoản", choose: "Đặt mật khẩu (12–1024 ký tự)", success: "Tài khoản đã được kích hoạt.",
    activation_invalid: "Link kích hoạt không hợp lệ.", activation_used: "Link kích hoạt đã được sử dụng.",
    activation_expired: "Link kích hoạt đã hết hạn.", invalid_request: "Kiểm tra link và độ dài mật khẩu.",
    try_again_later: "Thao tác quá nhiều lần. Hãy đợi một phút rồi thử lại.",
  },
};

export function importMessage(locale: keyof typeof importCopy, code: string, fallback: string) {
  const copy = importCopy[locale];
  return Object.hasOwn(copy, code) ? copy[code as keyof typeof copy] : fallback;
}
