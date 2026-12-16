import SwiftUI
import PhotosUI
import Vision
import Security
import UIKit
import Foundation

private enum Palette {
    static let green = Color(red: 0.18, green: 0.35, blue: 0.28)
    static let sage = Color(red: 0.48, green: 0.61, blue: 0.49)
    static let ink = Color(red: 0.14, green: 0.24, blue: 0.19)
    static let muted = Color(red: 0.52, green: 0.57, blue: 0.52)
    static let canvas = Color(red: 0.965, green: 0.972, blue: 0.952)
    static let line = Color(red: 0.89, green: 0.91, blue: 0.87)
}

@main
struct TronhaTenantApp: App {
    @StateObject private var store = TenantStore()
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            TenantTabs()
            .environmentObject(store)
            .tint(Palette.green)
            .preferredColorScheme(.light)
            .onChange(of: scenePhase) { _, phase in
                if phase == .active && !store.token.isEmpty { Task { await store.refresh() } }
            }
        }
    }
}

private struct InvoiceLine: Identifiable {
    let id = UUID()
    let name: String
    let quantity: Double
    let unit: String
    let rate: Double
    let amount: Double
    init(_ json: [String: Any]) {
        name = json["name"] as? String ?? "Khoản phí"
        quantity = (json["qty"] as? NSNumber)?.doubleValue ?? 0
        unit = json["unit"] as? String ?? ""
        rate = (json["rate"] as? NSNumber)?.doubleValue ?? 0
        amount = (json["amount"] as? NSNumber)?.doubleValue ?? 0
    }
}

private struct RentalInvoice: Identifiable {
    let id: String
    let month: String
    let due: String
    let status: String
    let room: String
    let total: Double
    let lines: [InvoiceLine]
    init(_ json: [String: Any]) {
        id = json["id"] as? String ?? UUID().uuidString
        month = json["month"] as? String ?? ""
        due = json["due"] as? String ?? ""
        status = json["status"] as? String ?? ""
        room = json["room"] as? String ?? ""
        total = (json["total"] as? NSNumber)?.doubleValue ?? 0
        lines = (json["lines"] as? [[String: Any]] ?? []).map(InvoiceLine.init)
    }
}

private struct TenantPayment: Identifiable {
    let id: String
    let invoiceId: String
    let amount: Double
    let reference: String
    let bank: String
    let account: String
    let accountName: String
    let qrURL: URL
    let autoConfirmation: Bool
    init?(_ json: [String: Any]) {
        guard let invoiceId=json["invoice"] as? String, let reference=json["reference"] as? String,
              let urlString=json["qr_url"] as? String, let url=URL(string:urlString) else { return nil }
        id=invoiceId; self.invoiceId=invoiceId; amount=(json["amount"] as? NSNumber)?.doubleValue ?? 0
        self.reference=reference; bank=json["bank"] as? String ?? "BIDV"; account=json["account"] as? String ?? ""
        accountName=json["account_name"] as? String ?? ""; qrURL=url
        autoConfirmation=json["auto_confirmation"] as? Bool ?? false
    }
}

private struct MeterReading: Identifiable {
    let id: Int
    let month: String
    let utility: String
    let reading: Double
    let usage: Double?
    let status: String
    let createdAt: String
    init(_ json: [String: Any]) {
        id = (json["id"] as? NSNumber)?.intValue ?? 0
        month = json["month"] as? String ?? ""
        utility = json["utility"] as? String ?? ""
        reading = (json["reading"] as? NSNumber)?.doubleValue ?? 0
        usage = (json["usage"] as? NSNumber)?.doubleValue
        status = json["status"] as? String ?? ""
        createdAt = json["created_at"] as? String ?? ""
    }
}

private struct TenantNotice: Identifiable {
    let id: Int
    let title: String
    let body: String
    let date: String
    let isRead: Bool
    init(_ json: [String: Any]) {
        id = (json["id"] as? NSNumber)?.intValue ?? 0
        title = json["title"] as? String ?? "Thông báo"
        body = json["body"] as? String ?? ""
        date = json["created_at"] as? String ?? ""
        isRead = json["read_at"] is String
    }
}

private struct ElectronicContract {
    let contractID: String
    let status: String
    let documentHash: String
    let document: [String: Any]
    let landlordSignature: String
    let landlordSignedAt: String
    let tenantSignature: String
    let tenantSignedAt: String

    init?(_ json: [String: Any]) {
        guard let id = json["contract_id"] as? String,
              let document = json["document_json"] as? [String: Any] else { return nil }
        contractID = id
        status = json["status"] as? String ?? ""
        documentHash = json["document_hash"] as? String ?? ""
        self.document = document
        landlordSignature = json["landlord_signature"] as? String ?? ""
        landlordSignedAt = json["landlord_signed_at"] as? String ?? ""
        tenantSignature = json["tenant_signature"] as? String ?? ""
        tenantSignedAt = json["tenant_signed_at"] as? String ?? ""
    }

    var needsTenantSignature: Bool { status == "Chờ khách ký" }
}

@MainActor
private final class TenantStore: ObservableObject {
    @Published var token = SecureToken.read()
    @Published var name = UserDefaults.standard.string(forKey: "tenant_name") ?? ""
    @Published var invoices: [RentalInvoice] = []
    @Published var readings: [MeterReading] = []
    @Published var notices: [TenantNotice] = []
    @Published var electronicContract: ElectronicContract?
    @Published var rooms: [RoomListing] = []
    @Published var isLoading = false
    @Published var error = ""
    @Published var success = ""
    @Published var serverAddress = UserDefaults.standard.string(forKey: "tenant_server") ?? "" {
        didSet { UserDefaults.standard.set(serverAddress, forKey: "tenant_server") }
    }

    private var baseURL: URL? {
        var value = serverAddress.trimmingCharacters(in: .whitespacesAndNewlines).trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        if !value.contains("://") { value = "https://" + value }
        return URL(string: value)
    }

    private func request(_ path: String, method: String = "GET", body: [String: Any]? = nil, authenticated: Bool = true, authToken: String? = nil) async throws -> [String: Any] {
        guard let base = baseURL, let host = base.host, !host.isEmpty,
              let url = URL(string: "/api/\(path)", relativeTo: base)?.absoluteURL else {
            throw TenantError.message("Nhập địa chỉ dịch vụ do chủ trọ cung cấp.")
        }
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.timeoutInterval = 90
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let bearer = authToken ?? token
        if authenticated && !bearer.isEmpty { request.setValue("Bearer \(bearer)", forHTTPHeaderField: "Authorization") }
        if let body { request.httpBody = try JSONSerialization.data(withJSONObject: body) }
        let data: Data
        let response: URLResponse
        do {
            (data, response) = try await URLSession.shared.data(for: request)
        } catch let error as URLError where [.networkConnectionLost, .notConnectedToInternet, .timedOut, .cannotConnectToHost, .cannotFindHost].contains(error.code) {
            throw TenantError.message("Mất kết nối tới máy chủ khi gửi dữ liệu. Hãy kiểm tra Wi‑Fi/địa chỉ máy chủ rồi thử lại.")
        }
        guard let http = response as? HTTPURLResponse else { throw TenantError.message("Phản hồi máy chủ không hợp lệ.") }
        let json = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any] ?? [:]
        guard (200..<300).contains(http.statusCode) else {
            if http.statusCode == 401 { logout() }
            throw TenantError.message(json["error"] as? String ?? "Không thể kết nối máy chủ (\(http.statusCode)).")
        }
        return json
    }

    func login(username: String, password: String) async throws {
        error = ""
        guard !serverAddress.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw TenantError.message("Ứng dụng chưa được cấu hình dịch vụ. Vui lòng liên hệ chủ trọ.")
        }
        let result = try await request("login", method: "POST", body: ["username": username, "password": password], authenticated: false)
        guard result["role"] as? String == "tenant" else { throw TenantError.message("Tài khoản này không phải tài khoản khách thuê.") }
        guard let newToken = result["token"] as? String, !newToken.isEmpty else { throw TenantError.message("Đăng nhập thất bại.") }
        token = newToken
        SecureToken.save(newToken)
        name = result["name"] as? String ?? "Khách thuê"
        UserDefaults.standard.set(name, forKey: "tenant_name")
        await refresh()
    }

    func refresh() async {
        guard !token.isEmpty else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            async let invoiceResult = request("invoices")
            async let readingResult = request("readings")
            async let noticeResult = request("notifications")
            async let contractResult = request("contract")
            let (invoiceJSON, readingJSON, noticeJSON, contractJSON) = try await (invoiceResult, readingResult, noticeResult, contractResult)
            invoices = (invoiceJSON["invoices"] as? [[String: Any]] ?? []).map(RentalInvoice.init)
            readings = (readingJSON["readings"] as? [[String: Any]] ?? []).map(MeterReading.init)
            notices = (noticeJSON["notifications"] as? [[String: Any]] ?? []).map(TenantNotice.init)
            electronicContract = (contractJSON["document"] as? [String: Any]).flatMap(ElectronicContract.init)
            error = ""
        } catch { self.error = error.localizedDescription }
    }

    func loadPublicRooms() async {
        guard !serverAddress.isEmpty else { rooms = []; return }
        do {
            let result = try await request("public/rooms", authenticated: false)
            rooms = (result["rooms"] as? [[String: Any]] ?? []).map(RoomListing.init)
        } catch { rooms = []; self.error = error.localizedDescription }
    }

    func sendReading(utility: String, value: Double, image: Data) async throws {
        guard let source = UIImage(data: image) else { throw TenantError.message("Không đọc được ảnh. Hãy chọn ảnh JPG hoặc PNG.") }
        let maxDimension: CGFloat = 1400
        let scale = min(1, maxDimension / max(source.size.width, source.size.height))
        let targetSize = CGSize(width: max(1, source.size.width * scale), height: max(1, source.size.height * scale))
        let renderer = UIGraphicsImageRenderer(size: targetSize)
        let resized = renderer.image { _ in source.draw(in: CGRect(origin: .zero, size: targetSize)) }
        guard let imageData = resized.jpegData(compressionQuality: 0.58) else { throw TenantError.message("Không nén được ảnh công tơ. Hãy chọn ảnh khác.") }
        guard imageData.count <= 2 * 1_048_576 else { throw TenantError.message("Ảnh sau khi nén vẫn quá lớn. Hãy chụp lại công tơ gần hơn.") }
        let encoded = imageData.base64EncodedString()
        _ = try await request("readings", method: "POST", body: [
            "utility": utility,
            "reading": value,
            "ocr_reading": value,
            "image": "data:image/jpeg;base64,\(encoded)"
        ])
        success = "Đã gửi chỉ số \(utility.lowercased()). Chỉ số đang chờ quản lý phê duyệt trước khi tính hóa đơn."
        await refresh()
    }

    func createPaymentQR(invoiceId: String) async throws -> TenantPayment {
        let json=try await request("invoices/pay", method: "POST", body: ["invoice": invoiceId])
        guard let payment=TenantPayment(json) else { throw TenantError.message("Không tạo được mã QR thanh toán.") }
        await refresh()
        return payment
    }

    func reportPayment(invoiceId: String) async throws {
        let json = try await request("invoices/payment-report", method: "POST", body: ["invoice": invoiceId])
        success = (json["status"] as? String) == "Đã thanh toán" ? "Thanh toán đã được xác nhận." : "Đã báo chuyển khoản. Chủ trọ sẽ xác nhận sau khi kiểm tra."
        await refresh()
    }

    func submitIncident(category: String, detail: String) async throws {
        let json = try await request("incidents", method: "POST", body: ["category": category, "detail": detail])
        success = json["message"] as? String ?? "Đã gửi báo cáo sự cố."
    }

    func markRead(_ id: Int) async {
        do { _ = try await request("notifications/read", method: "POST", body: ["id": id]); await refresh() }
        catch { self.error = error.localizedDescription }
    }

    func signElectronicContract(signature: Data) async throws {
        let image = "data:image/png;base64,\(signature.base64EncodedString())"
        _ = try await request("contract/sign", method: "POST", body: ["signature": image, "consent": true])
        success = "Đã ký và gửi hợp đồng cho chủ trọ xác nhận."
        await refresh()
    }

    func changePassword(old: String, new: String) async throws {
        _ = try await request("password", method: "POST", body: ["old_password": old, "new_password": new])
        success = "Mật khẩu đã được cập nhật."
    }

    func logout() {
        let oldToken = token
        if !oldToken.isEmpty { Task { _ = try? await request("logout", method: "POST", body: [:], authToken: oldToken) } }
        token = ""; name = ""; invoices = []; readings = []; notices = []; electronicContract = nil
        SecureToken.clear(); UserDefaults.standard.removeObject(forKey: "tenant_name")
    }

    private func money(_ value: Double) -> String { value.formatted(.number.locale(Locale(identifier: "vi_VN"))) + " ₫" }
}

private enum TenantError: LocalizedError {
    case message(String)
    var errorDescription: String? { if case .message(let message) = self { return message }; return nil }
}

private struct RoomListing: Identifiable {
    let id: String
    let building: String
    let floor: String
    let size: Double
    let rent: Double
    let note: String
    let electricRate: Double
    let waterRate: Double
    let internetFee: Double
    init(_ json: [String: Any]) {
        id = json["id"] as? String ?? ""
        building = json["building"] as? String ?? ""
        floor = json["floor"] as? String ?? ""
        size = (json["size"] as? NSNumber)?.doubleValue ?? 0
        rent = (json["rent"] as? NSNumber)?.doubleValue ?? 0
        note = json["note"] as? String ?? ""
        electricRate = (json["electric_rate"] as? NSNumber)?.doubleValue ?? 0
        waterRate = (json["water_rate"] as? NSNumber)?.doubleValue ?? 0
        internetFee = (json["internet_fee"] as? NSNumber)?.doubleValue ?? 0
    }
    var title: String { note.components(separatedBy: ".").first ?? "Phòng \(id)" }
    var priceText: String { rent.formatted(.number.locale(Locale(identifier: "vi_VN"))) + " đ" }
}

private struct DiscoveryScreen: View {
    @EnvironmentObject private var store: TenantStore
    @State private var query = ""
    @State private var filters = false
    @State private var configureServer = false
    @State private var maximum = 6_000_000.0
    private var filtered: [RoomListing] { store.rooms.filter { $0.rent <= maximum && (query.isEmpty || "\($0.title) \($0.building) \($0.id)".localizedStandardContains(query)) } }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Text("Tìm một nơi để ở. Chọn một nơi để yêu.").font(.subheadline).foregroundStyle(.secondary)
                ForEach(filtered) { room in
                    NavigationLink { RoomDetailScreen(room: room) } label: {
                        VStack(alignment: .leading, spacing: 0) {
                            ZStack { Palette.sage.opacity(0.18); Image(systemName: "house.fill").font(.system(size: 38)).foregroundStyle(Palette.green) }
                                .frame(maxWidth: .infinity).aspectRatio(16 / 9, contentMode: .fit)
                            VStack(alignment: .leading, spacing: 8) {
                                (Text(room.priceText).font(.title3.bold()) + Text(" / tháng").font(.caption).foregroundColor(.secondary)).foregroundColor(Palette.green)
                                Text(room.title).font(.headline).foregroundStyle(Palette.ink)
                                Label("\(room.building) · Phòng \(room.id)", systemImage: "mappin.and.ellipse").font(.caption).foregroundStyle(.secondary)
                                Label("\(room.size.formatted()) m²", systemImage: "square.dashed").font(.caption).foregroundStyle(.secondary)
                            }.padding(16).frame(maxWidth: .infinity, alignment: .leading)
                        }.background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 17)).clipShape(RoundedRectangle(cornerRadius: 17))
                    }.buttonStyle(.plain)
                }
                if filtered.isEmpty {
                    ContentUnavailableView {
                        Label("Chưa có phòng trống", systemImage: "house")
                    } description: {
                        Text(store.serverAddress.isEmpty ? "Nhập địa chỉ dịch vụ của chủ trọ để tải dữ liệu phòng." : "Chưa có phòng trống phù hợp.")
                    } actions: {
                        if store.serverAddress.isEmpty {
                            Button("Nhập địa chỉ dịch vụ") { configureServer = true }.buttonStyle(.borderedProminent)
                        }
                    }
                }
            }.padding(16)
        }
        .background(Palette.canvas).navigationTitle("Tìm phòng trọ")
        .task { await store.loadPublicRooms() }
        .onChange(of: store.serverAddress) { _, _ in Task { await store.loadPublicRooms() } }
        .sheet(isPresented: $configureServer) { LoginScreen().environmentObject(store) }
        .searchable(text: $query, prompt: "Bạn muốn sống ở đâu?")
        .toolbar { ToolbarItem(placement: .topBarTrailing) { Button { filters = true } label: { Image(systemName: "slider.horizontal.3") }.accessibilityLabel("Bộ lọc") } }
        .sheet(isPresented: $filters) {
            NavigationStack { Form { Section("Ngân sách tối đa") {
                Text(maximum.formatted(.number.locale(Locale(identifier: "vi_VN"))) + " đ / tháng")
                Slider(value: $maximum, in: 2_000_000...6_000_000, step: 100_000)
            }}.navigationTitle("Bộ lọc").navigationBarTitleDisplayMode(.inline)
                .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Xong") { filters = false } } }
            }.presentationDetents([.medium])
        }
    }
}

private struct RoomDetailScreen: View {
    let room: RoomListing
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                ZStack { Palette.sage.opacity(0.18); Image(systemName: "house.fill").font(.system(size: 54)).foregroundStyle(Palette.green) }
                    .frame(height: 220).frame(maxWidth: .infinity)
                VStack(alignment: .leading, spacing: 13) {
                    Label("Phòng trống trong dữ liệu chủ trọ", systemImage: "checkmark.circle").font(.caption).foregroundStyle(.secondary)
                    Text(room.title).font(.title2.bold())
                    Text(room.priceText + " / tháng").font(.headline).foregroundStyle(Palette.green)
                    Label("\(room.building) · Phòng \(room.id)", systemImage: "mappin.and.ellipse").foregroundStyle(.secondary)
                    Text(room.note).font(.subheadline).foregroundStyle(.secondary)
                }.padding(.horizontal, 16)
                Form { Section("Chi phí tiện ích từ dữ liệu phòng") {
                    LabeledContent { Text("\(room.electricRate.formatted()) đ / kWh") } label: { Label("Điện", systemImage: "bolt.fill") }
                    LabeledContent { Text("\(room.waterRate.formatted()) đ / m³") } label: { Label("Nước", systemImage: "drop.fill") }
                    LabeledContent { Text("\(room.internetFee.formatted()) đ / tháng") } label: { Label("Wifi", systemImage: "wifi") }
                }}.formStyle(.grouped).scrollDisabled(true).frame(height: 220)
            }
        }.background(Palette.canvas).safeAreaInset(edge: .bottom) {
            Text("Giá và thông tin được tải từ database của chủ trọ").font(.caption).frame(maxWidth: .infinity).padding(14).background(.ultraThinMaterial)
        }
    }
}

private enum SecureToken {
    private static let service = "vn.tronha.tenant"
    private static let account = "session-token"
    static func read() -> String {
        let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service, kSecAttrAccount as String: account, kSecReturnData as String: true, kSecMatchLimit as String: kSecMatchLimitOne]
        var result: CFTypeRef?
        guard SecItemCopyMatching(query as CFDictionary, &result) == errSecSuccess, let data = result as? Data else { return "" }
        return String(data: data, encoding: .utf8) ?? ""
    }
    static func save(_ token: String) {
        clear()
        let item: [String: Any] = [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service, kSecAttrAccount as String: account, kSecValueData as String: Data(token.utf8)]
        SecItemAdd(item as CFDictionary, nil)
    }
    static func clear() {
        SecItemDelete([kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service, kSecAttrAccount as String: account] as CFDictionary)
    }
}

private struct LoginScreen: View {
    @EnvironmentObject private var store: TenantStore
    @Environment(\.dismiss) private var dismiss
    @State private var username = ""
    @State private var password = ""
    @State private var busy = false
    @FocusState private var focused: Bool

    var body: some View {
        ZStack {
            Palette.canvas.ignoresSafeArea()
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    HStack {
                        BrandMark()
                        Spacer()
                        Button { dismiss() } label: { Image(systemName: "xmark").font(.caption.weight(.semibold)).padding(9).background(.white, in: Circle()) }
                            .accessibilityLabel("Đóng đăng nhập")
                    }.padding(.top, 18)
                    Text("Chốn ở của bạn,\ntrong tầm tay.")
                        .font(.system(size: 34, weight: .semibold, design: .serif)).tracking(-0.6)
                        .foregroundStyle(Palette.ink).padding(.top, 42)
                    Text("Theo dõi hóa đơn, gửi chỉ số và nhận tin từ chủ trọ.")
                        .font(.subheadline).foregroundStyle(Palette.muted).padding(.top, 10)
                    VStack(alignment: .leading, spacing: 16) {
                        Text("ĐĂNG NHẬP KHÁCH THUÊ").font(.caption2.weight(.bold)).tracking(1.5).foregroundStyle(Palette.sage)
                        TextField("Địa chỉ máy chủ (vd. http://192.168.1.20:8765)", text: $store.serverAddress)
                            .keyboardType(.URL).textInputAutocapitalization(.never).autocorrectionDisabled()
                            .padding(15).background(.white, in: RoundedRectangle(cornerRadius: 12))
                            .overlay(RoundedRectangle(cornerRadius: 12).stroke(Palette.line))
                        LabeledTextField(title: "Số điện thoại", placeholder: "Nhập số điện thoại", text: $username, keyboard: .phonePad)
                        SecureField("Mật khẩu", text: $password).padding(15).background(.white, in: RoundedRectangle(cornerRadius: 12)).overlay(RoundedRectangle(cornerRadius: 12).stroke(Palette.line))
                        if !store.error.isEmpty { Text(store.error).font(.footnote).foregroundStyle(.red) }
                        Button {
                            focused = false; busy = true
                            Task { defer { busy = false }; do { try await store.login(username: username, password: password) } catch { store.error = error.localizedDescription } }
                        } label: { HStack { Spacer(); Text(busy ? "Đang đăng nhập…" : "Đăng nhập").fontWeight(.semibold); Spacer() }.padding(16) }
                            .buttonStyle(.borderedProminent).tint(Palette.green).disabled(busy || username.isEmpty || password.isEmpty)
                    }
                    .padding(20).background(.white, in: RoundedRectangle(cornerRadius: 22)).overlay(RoundedRectangle(cornerRadius: 22).stroke(Palette.line))
                    .padding(.top, 30)
                }.padding(.horizontal, 22).padding(.bottom, 30)
            }
        }
        .onChange(of: store.token) { _, value in if !value.isEmpty { dismiss() } }
    }
}

private struct TenantTabs: View {
    @EnvironmentObject private var store: TenantStore
    @State private var showLogin = false
    @State private var selection = 0
    var body: some View {
        TabView(selection: $selection) {
            NavigationStack { MyRoomTab(showLogin: $showLogin) }
                .tabItem { Label("Trang chủ", systemImage: "house.fill") }.tag(0)
            NavigationStack { ElectronicContractScreen(showLogin: $showLogin) }
                .tabItem { Label("Hợp đồng", systemImage: "signature") }
                .badge(store.electronicContract?.needsTenantSignature == true ? 1 : 0).tag(1)
            NavigationStack { MeterTab(showLogin: $showLogin) }
                .tabItem { Label("Gửi chỉ số", systemImage: "bolt.water.fill") }.tag(2)
            NavigationStack { InvoiceTab(showLogin: $showLogin) }
                .tabItem { Label("Hóa đơn", systemImage: "doc.text.fill") }.tag(3)
            NavigationStack { AccountScreen(showLogin: $showLogin) }
                .tabItem { Label("Cá nhân", systemImage: "person.fill") }.tag(4)
        }
        .onChange(of: store.electronicContract?.status) { _, status in
            if status == "Chờ khách ký" { selection = 1 }
        }
        .task { await store.refresh() }
        .refreshable { await store.refresh() }
        .tint(Palette.green)
        .sheet(isPresented: $showLogin) { LoginScreen().environmentObject(store) }
    }
}

private struct MeterTab: View {
    @EnvironmentObject private var store: TenantStore
    @Binding var showLogin: Bool
    var body: some View {
        Group {
            if store.token.isEmpty {
                AccessRequiredView(title: "Gửi chỉ số", message: "Đăng nhập để gửi ảnh và chỉ số điện nước cho quản lý phê duyệt.", showLogin: $showLogin)
            } else { MeterScreen() }
        }
    }
}

private struct MyRoomTab: View {
    @EnvironmentObject private var store: TenantStore
    @Binding var showLogin: Bool
    var body: some View {
        Group {
            if store.token.isEmpty {
                AccessRequiredView(title: "Trang chủ", message: "Đăng nhập để xem phòng thuê, hóa đơn và nhận thông báo.", showLogin: $showLogin)
            } else {
                OverviewScreen()
            }
        }
    }
}

private struct InvoiceTab: View {
    @EnvironmentObject private var store: TenantStore
    @Binding var showLogin: Bool
    var body: some View {
        Group {
            if store.token.isEmpty {
                AccessRequiredView(title: "Hóa đơn", message: "Đăng nhập để xem hóa đơn và hạn thanh toán.", showLogin: $showLogin)
            } else {
                InvoiceScreen()
            }
        }
    }
}

private struct AccessRequiredView: View {
    let title: String
    let message: String
    @Binding var showLogin: Bool
    var body: some View {
        ContentUnavailableView {
            Label(title, systemImage: "person.crop.circle")
        } description: {
            Text(message)
        } actions: {
            Button("Đăng nhập khách thuê") { showLogin = true }.buttonStyle(.borderedProminent).tint(Palette.green)
        }
        .navigationTitle(title)
    }
}

private struct ElectronicContractScreen: View {
    @EnvironmentObject private var store: TenantStore
    @Binding var showLogin: Bool
    @State private var signatureData: Data?
    @State private var consent = false
    @State private var busy = false
    @State private var signError = ""

    var body: some View {
        Group {
            if store.token.isEmpty {
                AccessRequiredView(title: "Hợp đồng", message: "Đăng nhập để xem và ký hợp đồng thuê phòng.", showLogin: $showLogin)
            } else if let contract = store.electronicContract {
                contractContent(contract)
            } else {
                ScrollView {
                    VStack(spacing: 14) {
                        ScreenHeading(kicker: "HỒ SƠ THUÊ PHÒNG", title: "Hợp đồng điện tử", subtitle: "Hợp đồng do chủ trọ gửi sẽ hiển thị tại đây.")
                        EmptyCard(title: "Chưa có hợp đồng", subtitle: "Khi chủ trọ tạo và ký hợp đồng, bạn có thể xem rồi ký điện tử trong mục này.", icon: "signature")
                        if !store.error.isEmpty { Text(store.error).font(.footnote).foregroundStyle(.red) }
                    }.padding(18)
                }
                .background(Palette.canvas)
                .refreshable { await store.refresh() }
            }
        }
        .navigationTitle("Hợp đồng")
        .navigationBarTitleDisplayMode(.inline)
    }

    @ViewBuilder
    private func contractContent(_ contract: ElectronicContract) -> some View {
        let document = contract.document
        let landlord = document["landlord"] as? [String: Any] ?? [:]
        let tenant = document["tenant"] as? [String: Any] ?? [:]
        let property = document["property"] as? [String: Any] ?? [:]
        let terms = document["terms"] as? [String: Any] ?? [:]
        let responsibilities = document["responsibilities"] as? [String: Any] ?? [:]
        let status = contract.status
        let statusMessage = status == "Chờ khách ký"
            ? "Hãy đọc kỹ nội dung rồi ký tên điện tử để gửi lại cho chủ trọ."
            : status == "Chờ chủ trọ ký"
                ? "Chủ trọ đang ký. Hợp đồng sẽ xuất hiện tại đây để bạn ký sau bước đó."
                : status == "Chờ chủ trọ xác nhận"
                    ? "Chữ ký của bạn đã được lưu. Hợp đồng đang chờ chủ trọ duyệt và xác nhận."
                    : status == "Đã ký"
                        ? "Hai bên đã ký và chủ trọ đã xác nhận hợp đồng."
                        : "Trạng thái hợp đồng: \(status)."

        ScrollView {
            VStack(alignment: .leading, spacing: 15) {
                VStack(alignment: .leading, spacing: 9) {
                    Text("HỢP ĐỒNG ĐIỆN TỬ").font(.caption2.weight(.bold)).tracking(1.5).foregroundStyle(Palette.sage)
                    Text(document["title"] as? String ?? "Hợp đồng thuê phòng trọ")
                        .font(.system(size: 25, weight: .semibold, design: .serif)).foregroundStyle(Palette.ink)
                    Text("Mã hợp đồng · \(contract.contractID)").font(.caption).foregroundStyle(Palette.muted)
                    HStack(spacing: 7) {
                        Image(systemName: status == "Đã ký" ? "checkmark.seal.fill" : (contract.needsTenantSignature ? "signature" : "clock.fill"))
                        Text(status == "Chờ khách ký" ? "Đang chờ bạn ký" : status)
                    }
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(status == "Đã ký" ? Palette.green : (contract.needsTenantSignature ? Color.orange : Palette.muted))
                    .padding(.horizontal, 11).padding(.vertical, 8)
                    .background(status == "Đã ký" ? Palette.green.opacity(0.1) : (contract.needsTenantSignature ? Color.orange.opacity(0.12) : Palette.line.opacity(0.55)), in: Capsule())
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(19).background(.white, in: RoundedRectangle(cornerRadius: 20))

                HStack(alignment: .top, spacing: 11) {
                    Image(systemName: contract.needsTenantSignature ? "exclamationmark.circle.fill" : "info.circle.fill").foregroundStyle(contract.needsTenantSignature ? Color.orange : Palette.green)
                    Text(statusMessage).font(.subheadline).foregroundStyle(Palette.ink).frame(maxWidth: .infinity, alignment: .leading)
                }.padding(15).background(contract.needsTenantSignature ? Color.orange.opacity(0.09) : Palette.green.opacity(0.08), in: RoundedRectangle(cornerRadius: 15))

                VStack(alignment: .leading, spacing: 12) {
                    Text("HAI BÊN KÝ HỢP ĐỒNG").font(.caption2.weight(.bold)).tracking(1.2).foregroundStyle(Palette.sage)
                    partyCard(title: "Bên cho thuê", party: landlord, signature: contract.landlordSignature, signedAt: contract.landlordSignedAt)
                    partyCard(title: "Bên thuê", party: tenant, signature: contract.tenantSignature, signedAt: contract.tenantSignedAt)
                }.padding(16).background(.white, in: RoundedRectangle(cornerRadius: 19))

                VStack(alignment: .leading, spacing: 13) {
                    Text("THÔNG TIN THUÊ").font(.caption2.weight(.bold)).tracking(1.2).foregroundStyle(Palette.sage)
                    LabeledContent("Địa chỉ", value: text(property["address"]))
                    LabeledContent("Phòng", value: "\(text(property["building"])) · \(text(property["room_id"]))")
                    LabeledContent("Thời hạn", value: "\(text(terms["start_date"])) – \(text(terms["end_date"]))")
                    LabeledContent("Tiền thuê", value: "\(money(number(terms["rent_monthly"]))) / tháng")
                    LabeledContent("Tiền đặt cọc", value: money(number(terms["deposit"])))
                    LabeledContent("Thanh toán", value: "\(text(terms["payment_method"])) · ngày \(text(terms["due_day"]))")
                    LabeledContent("Số người ở", value: "\(text(terms["occupants"])) người")
                    Divider()
                    Text("Điện \(money(number(terms["electric_rate"]))) / kWh · Nước \(money(number(terms["water_rate"]))) / \(text(terms["water_unit"]))")
                        .font(.caption).foregroundStyle(Palette.muted)
                    DisclosureGroup("Điều khoản và trách nhiệm") {
                        VStack(alignment: .leading, spacing: 13) {
                            responsibilitySection("Bên cho thuê", items: responsibilities["landlord"] as? [String] ?? [])
                            responsibilitySection("Bên thuê", items: responsibilities["tenant"] as? [String] ?? [])
                            responsibilitySection("Thỏa thuận chung", items: responsibilities["common"] as? [String] ?? [])
                        }.padding(.top, 12)
                    }.font(.subheadline.weight(.semibold)).tint(Palette.green)
                }.padding(17).background(.white, in: RoundedRectangle(cornerRadius: 19))

                if contract.needsTenantSignature { signatureForm }
                if !store.error.isEmpty { Text(store.error).font(.footnote).foregroundStyle(.red) }
            }.padding(18)
        }
        .background(Palette.canvas)
        .refreshable { await store.refresh() }
        .onChange(of: contract.contractID) { _, _ in signatureData = nil; consent = false; signError = "" }
    }

    private var signatureForm: some View {
        VStack(alignment: .leading, spacing: 13) {
            VStack(alignment: .leading, spacing: 5) {
                Text("BƯỚC CUỐI · CHỮ KÝ CỦA BẠN").font(.caption2.weight(.bold)).tracking(1.2).foregroundStyle(Palette.sage)
                Text("Ký hợp đồng").font(.title3.weight(.semibold)).foregroundStyle(Palette.ink)
                Text("Ký vào khung bằng ngón tay. Bạn có thể xóa và ký lại trước khi gửi.").font(.caption).foregroundStyle(Palette.muted)
            }
            SignatureCanvas(signatureData: $signatureData).frame(height: 170)
                .clipShape(RoundedRectangle(cornerRadius: 13))
                .overlay(RoundedRectangle(cornerRadius: 13).stroke(Palette.line))
            HStack {
                Button(role: .cancel) { signatureData = nil } label: { Label("Xóa chữ ký", systemImage: "eraser") }
                    .buttonStyle(.bordered)
                Spacer()
                Text(signatureData == nil ? "Chưa ký" : "Đã có chữ ký").font(.caption).foregroundStyle(Palette.muted)
            }
            Toggle(isOn: $consent) {
                Text("Tôi đã đọc, đồng ý nội dung hợp đồng và xác nhận đây là chữ ký của tôi.").font(.caption)
            }.tint(Palette.green)
            if !signError.isEmpty { Text(signError).font(.caption).foregroundStyle(.red) }
            Button {
                guard let signatureData else { signError = "Hãy ký tên vào khung trước khi gửi."; return }
                busy = true; signError = ""
                Task {
                    defer { busy = false }
                    do {
                        try await store.signElectronicContract(signature: signatureData)
                        self.signatureData = nil; consent = false
                    } catch { signError = error.localizedDescription }
                }
            } label: {
                HStack { Spacer(); Text(busy ? "Đang gửi chữ ký…" : "Ký và gửi chủ trọ duyệt").fontWeight(.semibold); Spacer() }
                    .padding(15)
            }
            .buttonStyle(.borderedProminent).tint(Palette.green)
            .disabled(busy || signatureData == nil || !consent)
        }
        .padding(17).background(.white, in: RoundedRectangle(cornerRadius: 19))
        .overlay(RoundedRectangle(cornerRadius: 19).stroke(Palette.sage.opacity(0.45)))
    }

    private func partyCard(title: String, party: [String: Any], signature: String, signedAt: String) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            HStack {
                Text(title.uppercased()).font(.caption2.weight(.bold)).tracking(1).foregroundStyle(Palette.muted)
                Spacer()
                Text(signature.isEmpty ? "Chưa ký" : "Đã ký").font(.caption2.weight(.semibold)).foregroundStyle(signature.isEmpty ? Palette.muted : Palette.green)
            }
            Text(text(party["name"])).font(.subheadline.weight(.semibold)).foregroundStyle(Palette.ink)
            Text("\(text(party["phone"])) · CCCD \(text(party["identity_number"]))").font(.caption).foregroundStyle(Palette.muted)
            Text(text(party["address"])).font(.caption).foregroundStyle(Palette.muted)
            if let data = Data(base64Encoded: signature), let image = UIImage(data: data) {
                Image(uiImage: image).resizable().scaledToFit().frame(height: 70).frame(maxWidth: .infinity, alignment: .leading)
                Text("Đã ký lúc \(signedAt)").font(.caption2).foregroundStyle(Palette.muted)
            }
        }.padding(13).frame(maxWidth: .infinity, alignment: .leading).background(Palette.canvas, in: RoundedRectangle(cornerRadius: 14))
    }

    @ViewBuilder
    private func responsibilitySection(_ title: String, items: [String]) -> some View {
        if !items.isEmpty {
            VStack(alignment: .leading, spacing: 5) {
                Text(title).font(.caption.weight(.semibold)).foregroundStyle(Palette.ink)
                ForEach(items, id: \.self) { item in Text("•  \(item)").font(.caption).foregroundStyle(Palette.muted).frame(maxWidth: .infinity, alignment: .leading) }
            }
        }
    }

    private func text(_ value: Any?) -> String {
        guard let value, !(value is NSNull) else { return "—" }
        return String(describing: value)
    }
    private func number(_ value: Any?) -> Double { (value as? NSNumber)?.doubleValue ?? Double(text(value)) ?? 0 }
}

private struct SignatureCanvas: UIViewRepresentable {
    @Binding var signatureData: Data?

    func makeCoordinator() -> Coordinator { Coordinator(self) }
    func makeUIView(context: Context) -> SignatureDrawingView {
        let view = SignatureDrawingView()
        view.onChange = { data in context.coordinator.parent.signatureData = data }
        return view
    }
    func updateUIView(_ uiView: SignatureDrawingView, context: Context) {
        context.coordinator.parent = self
        uiView.onChange = { data in context.coordinator.parent.signatureData = data }
        if signatureData == nil && !uiView.isEmpty { uiView.clear() }
    }

    final class Coordinator {
        var parent: SignatureCanvas
        init(_ parent: SignatureCanvas) { self.parent = parent }
    }
}

private final class SignatureDrawingView: UIView {
    private var strokes: [UIBezierPath] = []
    private var activeStroke: UIBezierPath?
    var onChange: ((Data) -> Void)?
    var isEmpty: Bool { strokes.isEmpty }

    override init(frame: CGRect) {
        super.init(frame: frame)
        backgroundColor = .white
        isMultipleTouchEnabled = false
        contentMode = .redraw
    }
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func draw(_ rect: CGRect) {
        UIColor.white.setFill(); UIRectFill(rect)
        let guide = UIBezierPath()
        guide.move(to: CGPoint(x: 12, y: bounds.height - 24)); guide.addLine(to: CGPoint(x: bounds.width - 12, y: bounds.height - 24))
        UIColor(red: 0.88, green: 0.92, blue: 0.88, alpha: 1).setStroke(); guide.lineWidth = 1; guide.stroke()
        UIColor(red: 0.14, green: 0.35, blue: 0.26, alpha: 1).setStroke()
        strokes.forEach { $0.stroke() }
    }

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let point = touches.first?.location(in: self) else { return }
        let path = UIBezierPath(); path.lineWidth = 3.2; path.lineCapStyle = .round; path.lineJoinStyle = .round
        path.move(to: point); strokes.append(path); activeStroke = path; setNeedsDisplay()
    }
    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let point = touches.first?.location(in: self) else { return }
        activeStroke?.addLine(to: point); setNeedsDisplay()
    }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) { finishStroke() }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) { finishStroke() }

    func clear() { strokes.removeAll(); activeStroke = nil; setNeedsDisplay() }
    private func finishStroke() {
        activeStroke = nil
        guard !strokes.isEmpty else { return }
        let format = UIGraphicsImageRendererFormat(); format.scale = 2; format.opaque = true
        let image = UIGraphicsImageRenderer(size: bounds.size, format: format).image { _ in draw(bounds) }
        if let data = image.pngData() { onChange?(data) }
    }
}

private struct OverviewScreen: View {
    @EnvironmentObject private var store: TenantStore
    private var current: RentalInvoice? { store.invoices.first }
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 22) {
                HStack { BrandMark(); Spacer(); Image(systemName: "leaf").foregroundStyle(Palette.sage) }
                VStack(alignment: .leading, spacing: 5) {
                    Text("XIN CHÀO").font(.caption2.weight(.bold)).tracking(2).foregroundStyle(Palette.sage)
                    Text(store.name.isEmpty ? "Chào bạn" : store.name).font(.system(size: 30, weight: .semibold, design: .serif)).foregroundStyle(Palette.ink)
                    Text("Không gian thuê, thông tin luôn rõ ràng.").font(.subheadline).foregroundStyle(Palette.muted)
                }
                if let invoice = current {
                    VStack(alignment: .leading, spacing: 16) {
                        HStack { Text("HÓA ĐƠN THÁNG \(invoice.month)").font(.caption2.weight(.bold)).tracking(1); Spacer(); StatusBadge(status: invoice.status) }
                        Text(money(invoice.total)).font(.system(size: 34, weight: .semibold, design: .serif))
                        HStack { Label("Phòng \(invoice.room)", systemImage: "door.left.hand.closed"); Spacer(); Text("Hạn \(invoice.due)") }
                            .font(.caption).foregroundStyle(.white.opacity(0.82))
                    }.padding(20).foregroundStyle(.white).background(Palette.green, in: RoundedRectangle(cornerRadius: 22))
                } else {
                    EmptyCard(title: "Chưa có hóa đơn", subtitle: "Hóa đơn mới sẽ xuất hiện tại đây.", icon: "doc.text")
                }
                HStack {
                    NavigationLink { IncidentScreen() } label: { QuickTile(title: "Báo cáo sự cố", subtitle: "Gửi yêu cầu hỗ trợ", icon: "wrench.and.screwdriver.fill", tint: .orange) }.buttonStyle(.plain)
                    NavigationLink { NoticeScreen() } label: { QuickTile(title: "Thông báo", subtitle: "\(store.notices.filter { !$0.isRead }.count) tin chưa đọc", icon: "bell", tint: Palette.sage) }.buttonStyle(.plain)
                }
                VStack(alignment: .leading, spacing: 14) {
                    HStack { Text("Chi tiết gần nhất").font(.headline); Spacer(); Text("\(store.invoices.count) hóa đơn").font(.caption).foregroundStyle(Palette.muted) }
                    if let invoice = current, !invoice.lines.isEmpty {
                        ForEach(invoice.lines) { line in HStack { Text(line.name).foregroundStyle(Palette.muted); Spacer(); Text(money(line.amount)).fontWeight(.medium) } }
                    } else { Text("Khi có hóa đơn, các khoản phí sẽ được liệt kê tại đây.").font(.caption).foregroundStyle(Palette.muted) }
                }.padding(18).background(.white, in: RoundedRectangle(cornerRadius: 18))
                if !store.error.isEmpty { Text(store.error).font(.footnote).foregroundStyle(.red) }
            }.padding(20)
        }
        .background(Palette.canvas).navigationBarHidden(true)
    }
}

private struct MeterScreen: View {
    @EnvironmentObject private var store: TenantStore
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                ScreenHeading(kicker: "CẬP NHẬT HÀNG THÁNG", title: "Chỉ số điện nước", subtitle: "Chụp ảnh công tơ để ghi nhận chỉ số.")
                MeterEntryCard(utility: "Điện", unit: "kWh")
                MeterEntryCard(utility: "Nước", unit: "m³")
                if !store.success.isEmpty { Label(store.success, systemImage: "checkmark.circle.fill").font(.footnote).foregroundStyle(Palette.green) }
                VStack(alignment: .leading, spacing: 12) {
                    Text("Lịch sử gửi").font(.headline)
                    if store.readings.isEmpty { Text("Chưa có chỉ số nào được gửi.").font(.caption).foregroundStyle(Palette.muted) }
                    ForEach(store.readings) { reading in
                        HStack {
                            Image(systemName: reading.utility == "Điện" ? "bolt.fill" : "drop.fill").foregroundStyle(reading.utility == "Điện" ? .orange : .blue)
                            VStack(alignment: .leading) { Text("\(reading.utility) · \(reading.month)").font(.subheadline.weight(.medium)); Text("\(reading.reading, specifier: "%.1f") · \(reading.status)").font(.caption).foregroundStyle(Palette.muted) }
                            Spacer(); if let usage = reading.usage { Text("+\(usage, specifier: "%.1f")").font(.caption).foregroundStyle(Palette.muted) }
                        }.padding(.vertical, 4)
                    }
                }.padding(18).background(.white, in: RoundedRectangle(cornerRadius: 18))
            }.padding(18)
        }.background(Palette.canvas).navigationBarTitleDisplayMode(.inline).navigationTitle("Chỉ số")
    }
}

private struct MeterEntryCard: View {
    @EnvironmentObject private var store: TenantStore
    let utility: String
    let unit: String
    @State private var photoItem: PhotosPickerItem?
    @State private var image: UIImage?
    @State private var imageData: Data?
    @State private var reading = ""
    @State private var busy = false
    @State private var error = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 13) {
            HStack { Image(systemName: utility == "Điện" ? "bolt.fill" : "drop.fill").foregroundStyle(utility == "Điện" ? .orange : .blue); Text("Công tơ \(utility)").font(.headline); Spacer(); Text(unit).font(.caption).foregroundStyle(Palette.muted) }
            Text("Chọn ảnh rõ mặt số; bạn có thể chỉnh lại số đọc trước khi gửi.").font(.caption).foregroundStyle(Palette.muted)
            if let image { Image(uiImage: image).resizable().scaledToFill().frame(height: 170).frame(maxWidth: .infinity).clipped().clipShape(RoundedRectangle(cornerRadius: 12)) }
            PhotosPicker(selection: $photoItem, matching: .images) { Label(image == nil ? "Chọn ảnh công tơ" : "Đổi ảnh", systemImage: "camera") }
                .buttonStyle(.bordered)
            TextField("Chỉ số hiện tại (\(unit))", text: $reading).keyboardType(.decimalPad).textFieldStyle(.roundedBorder)
            if !error.isEmpty { Text(error).font(.caption).foregroundStyle(.red) }
            Button {
                guard let value = Double(reading.replacingOccurrences(of: ",", with: ".")), value >= 0, let imageData else { error = "Chọn ảnh và nhập chỉ số hợp lệ trước khi gửi."; return }
                busy = true; error = ""
                Task { defer { busy = false }; do { try await store.sendReading(utility: utility, value: value, image: imageData) } catch { self.error = error.localizedDescription } }
            } label: { HStack { Spacer(); Text(busy ? "Đang gửi…" : "Gửi chỉ số \(utility.lowercased())"); Spacer() } }
                .buttonStyle(.borderedProminent).tint(Palette.green).disabled(busy)
        }.padding(17).background(.white, in: RoundedRectangle(cornerRadius: 19))
        .onChange(of: photoItem) { _, newItem in
            guard let newItem else { return }
            Task {
                do {
                    guard let data = try await newItem.loadTransferable(type: Data.self), let selected = UIImage(data: data) else { throw TenantError.message("Không đọc được ảnh.") }
                    image = selected; imageData = selected.jpegData(compressionQuality: 0.78)
                    if let cgImage = selected.cgImage, let number = await recognizeNumber(cgImage) { reading = number }
                    error = ""
                } catch { self.error = error.localizedDescription }
            }
        }
    }

    private func recognizeNumber(_ image: CGImage) async -> String? {
        await Task.detached(priority: .userInitiated) {
            let request = VNRecognizeTextRequest(); request.recognitionLevel = .accurate; request.recognitionLanguages = ["en-US"]
            try? VNImageRequestHandler(cgImage: image).perform([request])
            let candidates = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }
            let regex = try? NSRegularExpression(pattern: "\\d+(?:[.,]\\d+)?")
            let matches = candidates.flatMap { text -> [String] in
                guard let regex else { return [] }
                let range = NSRange(text.startIndex..., in: text)
                return regex.matches(in: text, range: range).compactMap { match in
                    guard let swiftRange = Range(match.range, in: text) else { return nil }
                    return String(text[swiftRange]).replacingOccurrences(of: ",", with: ".")
                }
            }
            return matches.max(by: { $0.count < $1.count })
        }.value
    }
}

private struct InvoiceScreen: View {
    @EnvironmentObject private var store: TenantStore
    @State private var payment: TenantPayment?
    var body: some View {
        List {
            if !store.error.isEmpty { Text(store.error).font(.footnote).foregroundStyle(.red) }
            if store.invoices.isEmpty { ContentUnavailableView("Chưa có hóa đơn", systemImage: "doc.text", description: Text("Hóa đơn của bạn sẽ hiển thị tại đây.")) }
            ForEach(store.invoices) { invoice in
                Section {
                    HStack(alignment: .firstTextBaseline) { Text(money(invoice.total)).font(.title2.weight(.semibold)); Spacer(); StatusBadge(status: invoice.status) }
                    LabeledContent("Phòng", value: invoice.room)
                    LabeledContent("Hạn thanh toán", value: invoice.due)
                    DisclosureGroup("Chi tiết các khoản phí") {
                        ForEach(invoice.lines) { line in
                            LabeledContent("\(line.name) · \(line.quantity.formatted()) \(line.unit) × \(money(line.rate))", value: money(line.amount))
                        }
                    }
                    if invoice.status == "Chưa thanh toán" || invoice.status == "Chờ thanh toán" {
                        Button {
                            Task { do { payment = try await store.createPaymentQR(invoiceId: invoice.id) } catch { store.error = error.localizedDescription } }
                        } label: { Label(invoice.status == "Chờ thanh toán" ? "Mở mã QR" : "Thanh toán bằng QR", systemImage: "qrcode") }
                    } else if invoice.status == "Chờ xác nhận thanh toán" {
                        Label("Đang chờ chủ trọ xác nhận", systemImage: "clock").font(.footnote).foregroundStyle(.orange)
                    }
                } header: { Text("Tháng \(invoice.month)") }
            }
        }.scrollContentBackground(.hidden).background(Palette.canvas).navigationTitle("Hóa đơn")
            .refreshable { await store.refresh() }
            .sheet(item: $payment) { qr in PaymentQRSheet(payment: qr).environmentObject(store) }
    }
}

private struct PaymentQRSheet: View {
    @EnvironmentObject private var store: TenantStore
    @Environment(\.dismiss) private var dismiss
    let payment: TenantPayment
    private var paid: Bool { store.invoices.first(where: { $0.id == payment.invoiceId })?.status == "Đã thanh toán" }
    private var reported: Bool { store.invoices.first(where: { $0.id == payment.invoiceId })?.status == "Chờ xác nhận thanh toán" }
    var body: some View {
        NavigationStack {
            VStack(spacing: 12) {
                Text("Hóa đơn \(payment.invoiceId)").font(.headline)
                Text(money(payment.amount)).font(.system(size: 30, weight: .bold, design: .rounded)).foregroundStyle(Palette.green)
                AsyncImage(url: payment.qrURL) { image in image.resizable().scaledToFit() } placeholder: { ProgressView() }
                    .frame(maxWidth: 320, maxHeight: 360).clipShape(RoundedRectangle(cornerRadius: 14))
                Text("\(payment.bank) · \(payment.accountName) · \(payment.account)").font(.footnote.weight(.semibold)).multilineTextAlignment(.center)
                Text("Nội dung chuyển khoản: \(payment.reference)").font(.footnote.monospaced()).textSelection(.enabled)
                Label(paid ? "Đã nhận tiền, hóa đơn đã thanh toán" : (reported ? "Đang chờ chủ trọ xác nhận" : (payment.autoConfirmation ? "Đang chờ ngân hàng xác nhận…" : "Đang chờ bạn báo đã chuyển khoản")), systemImage: paid ? "checkmark.circle.fill" : "clock")
                    .font(.footnote.weight(.semibold)).foregroundStyle(paid ? Palette.green : .orange).padding(.top, 4)
                if !paid && !reported {
                    Button(payment.autoConfirmation ? "Chưa cập nhật? Báo đã chuyển khoản" : "Tôi đã chuyển khoản") {
                        Task { do { try await store.reportPayment(invoiceId: payment.invoiceId) } catch { store.error = error.localizedDescription } }
                    }.buttonStyle(.borderedProminent).tint(Palette.green)
                }
                Text(payment.autoConfirmation ? "Hệ thống tự xác nhận khi ngân hàng gửi thông báo; nếu trạng thái chưa đổi, bấm nút để báo chủ trọ." : "Sau khi chuyển khoản, bấm nút trên để báo chủ trọ xác nhận.")
                    .font(.caption).foregroundStyle(Palette.muted).multilineTextAlignment(.center)
                Spacer(minLength: 0)
            }.padding(20).background(Palette.canvas).toolbar { ToolbarItem(placement: .topBarTrailing) { Button("Đóng") { dismiss() } } }
        }
        .task {
            while !Task.isCancelled && !paid {
                try? await Task.sleep(nanoseconds: 4_000_000_000)
                await store.refresh()
            }
        }
        .presentationDetents([.large])
    }
}

private struct NoticeScreen: View {
    @EnvironmentObject private var store: TenantStore
    var body: some View {
        List {
            if store.notices.isEmpty { ContentUnavailableView("Chưa có thông báo", systemImage: "bell", description: Text("Tin nhắn từ chủ trọ sẽ hiển thị tại đây.")) }
            ForEach(store.notices) { notice in
                Button { if !notice.isRead { Task { await store.markRead(notice.id) } } } label: {
                    HStack(alignment: .top, spacing: 12) {
                        Circle().fill(notice.isRead ? Palette.line : Palette.sage).frame(width: 9, height: 9).padding(.top, 6)
                        VStack(alignment: .leading, spacing: 5) { Text(notice.title).font(.subheadline.weight(.semibold)); Text(notice.body).font(.caption).foregroundStyle(Palette.muted); Text(notice.date).font(.caption2).foregroundStyle(Palette.muted) }
                        Spacer(minLength: 0)
                    }.foregroundStyle(Palette.ink).padding(.vertical, 5)
                }.buttonStyle(.plain)
            }
        }.scrollContentBackground(.hidden).background(Palette.canvas).navigationTitle("Thông báo")
            .refreshable { await store.refresh() }
    }
}

private struct IncidentScreen: View {
    @EnvironmentObject private var store: TenantStore
    @State private var category = "Điện, nước"
    @State private var detail = ""
    @State private var message = ""
    @State private var busy = false
    private let categories = ["Điện, nước", "Wifi", "Gửi xe", "Thiết bị phòng", "Khác"]
    var body: some View {
        Form {
            Section("Nội dung sự cố") {
                Picker("Loại sự cố", selection: $category) { ForEach(categories, id: \.self) { Text($0) } }
                TextEditor(text: $detail).frame(minHeight: 150).overlay(alignment: .topLeading) {
                    if detail.isEmpty { Text("Mô tả tình trạng và vị trí xảy ra…").foregroundStyle(.tertiary).padding(.top, 8).padding(.leading, 5).allowsHitTesting(false) }
                }
                Text("Thông tin sẽ được gửi cho chủ trọ để xử lý.").font(.caption).foregroundStyle(Palette.muted)
            }
            if !message.isEmpty { Text(message).font(.footnote).foregroundStyle(Palette.green) }
            Button(busy ? "Đang gửi…" : "Gửi báo cáo") {
                busy = true; message = ""
                Task { defer { busy = false }; do { try await store.submitIncident(category: category, detail: detail); message = store.success; detail = "" } catch { message = error.localizedDescription } }
            }.disabled(busy || detail.trimmingCharacters(in: .whitespacesAndNewlines).count < 5)
        }.scrollContentBackground(.hidden).background(Palette.canvas).navigationTitle("Báo cáo sự cố")
    }
}

private struct AccountScreen: View {
    @EnvironmentObject private var store: TenantStore
    @Binding var showLogin: Bool
    @State private var oldPassword = ""
    @State private var newPassword = ""
    @State private var error = ""
    @State private var busy = false
    @State private var showPasswordForm = false
    var body: some View {
        Form {
            Section {
                HStack(spacing: 13) {
                    Image(systemName: "person.crop.circle.fill").font(.system(size: 40)).foregroundStyle(Palette.sage)
                    VStack(alignment: .leading) {
                        Text(store.token.isEmpty ? "Tài khoản khách thuê" : store.name).font(.headline)
                        Text(store.token.isEmpty ? "Đăng nhập để quản lý thông tin thuê" : "Đã kết nối với Nhà trọ An Nhiên").font(.caption).foregroundStyle(Palette.muted)
                    }
                }
                if store.token.isEmpty {
                    Button("Đăng nhập khách thuê") { showLogin = true }.frame(maxWidth: .infinity)
                }
            }
            if !store.token.isEmpty {
                Section("Thông tin tài khoản") {
                    LabeledContent("Khách thuê", value: store.name.isEmpty ? "Khách thuê" : store.name)
                    NavigationLink { NoticeScreen() } label: {
                        Label("Thông báo", systemImage: "bell")
                    }
                    NavigationLink { IncidentScreen() } label: {
                        Label("Báo cáo sự cố", systemImage: "wrench.and.screwdriver")
                    }
                }
                Section("Bảo mật") {
                    Button { showPasswordForm.toggle(); error = "" } label: {
                        Label(showPasswordForm ? "Đóng đổi mật khẩu" : "Đổi mật khẩu", systemImage: "key")
                    }
                    if showPasswordForm {
                        SecureField("Mật khẩu hiện tại", text: $oldPassword)
                        SecureField("Mật khẩu mới (tối thiểu 10 ký tự)", text: $newPassword)
                        Button(busy ? "Đang cập nhật…" : "Lưu mật khẩu mới") {
                            busy = true; error = ""
                            Task {
                                defer { busy = false }
                                do {
                                    try await store.changePassword(old: oldPassword, new: newPassword)
                                    oldPassword = ""; newPassword = ""; showPasswordForm = false
                                } catch { self.error = error.localizedDescription }
                            }
                        }.disabled(busy || oldPassword.isEmpty || newPassword.count < 10)
                        if !error.isEmpty { Text(error).font(.caption).foregroundStyle(.red) }
                    }
                }
                Section { Button("Đăng xuất", role: .destructive) { store.logout() } }
            }
        }.scrollContentBackground(.hidden).background(Palette.canvas).navigationTitle("Cá nhân")
    }
}

private struct BrandMark: View {
    var body: some View { HStack(spacing: 9) { Image(systemName: "house.and.flag.fill").font(.title3).foregroundStyle(Palette.green); Text("Nhà trọ An Nhiên").font(.system(size: 19, weight: .bold, design: .serif)).foregroundStyle(Palette.ink) } }
}
private struct ScreenHeading: View {
    let kicker: String; let title: String; let subtitle: String
    var body: some View { VStack(alignment: .leading, spacing: 7) { Text(kicker).font(.caption2.weight(.bold)).tracking(1.7).foregroundStyle(Palette.sage); Text(title).font(.system(size: 28, weight: .semibold, design: .serif)).foregroundStyle(Palette.ink); Text(subtitle).font(.subheadline).foregroundStyle(Palette.muted) }.frame(maxWidth: .infinity, alignment: .leading).padding(.vertical, 8) }
}
private struct StatusBadge: View {
    let status: String
    var body: some View { Text(status).font(.caption2.weight(.semibold)).padding(.horizontal, 10).padding(.vertical, 6).background(status == "Đã thanh toán" ? Color.green.opacity(0.13) : Color.orange.opacity(0.14), in: Capsule()).foregroundStyle(status == "Đã thanh toán" ? Color.green : Color.orange) }
}
private struct EmptyCard: View {
    let title: String; let subtitle: String; let icon: String
    var body: some View { HStack(spacing: 14) { Image(systemName: icon).font(.title2).foregroundStyle(Palette.sage); VStack(alignment: .leading, spacing: 4) { Text(title).font(.headline); Text(subtitle).font(.caption).foregroundStyle(Palette.muted) } }.frame(maxWidth: .infinity, alignment: .leading).padding(18).background(.white, in: RoundedRectangle(cornerRadius: 18)) }
}
private struct QuickTile: View {
    let title: String; let subtitle: String; let icon: String; let tint: Color
    var body: some View { VStack(alignment: .leading, spacing: 10) { Image(systemName: icon).font(.title3).foregroundStyle(tint); Text(title).font(.subheadline.weight(.semibold)); Text(subtitle).font(.caption).foregroundStyle(Palette.muted) }.frame(maxWidth: .infinity, minHeight: 105, alignment: .leading).padding(15).background(.white, in: RoundedRectangle(cornerRadius: 17)) }
}
private struct LabeledTextField: View {
    let title: String; let placeholder: String; @Binding var text: String; var keyboard: UIKeyboardType = .default
    var body: some View { VStack(alignment: .leading, spacing: 7) { Text(title).font(.caption.weight(.medium)).foregroundStyle(Palette.muted); TextField(placeholder, text: $text).keyboardType(keyboard).textInputAutocapitalization(.never).autocorrectionDisabled().padding(15).background(.white, in: RoundedRectangle(cornerRadius: 12)).overlay(RoundedRectangle(cornerRadius: 12).stroke(Palette.line)) } }
}
private func money(_ value: Double) -> String { value.formatted(.number.locale(Locale(identifier: "vi_VN"))) + " ₫" }
