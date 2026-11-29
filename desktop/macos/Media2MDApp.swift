import SwiftUI
import AppKit
import UniformTypeIdentifiers

final class ConverterViewModel: ObservableObject {
    @Published var inputPaths: [String] = []
    @Published var urlInput: String = ""
    @Published var channelMaxItems: Int = 50
    @Published var outputDir: String
    @Published var outputFormat: String = "both"
    @Published var language: String = "vi"
    @Published var whisperModel: String = "mlx-community/whisper-large-v3-turbo"
    @Published var includeTimestamps: Bool = true
    @Published var includeFrontmatter: Bool = true
    @Published var preferCaptions: Bool = true
    @Published var overwrite: Bool = false

    @Published var selectedPaths: Set<String> = []
    @Published var isDropTargeted: Bool = false
    @Published var isScanningChannel: Bool = false
    @Published var isRunning: Bool = false
    @Published var progress: Double = 0.0
    @Published var statusText: String = "Sẵn sàng"
    @Published var logs: String = ""

    let appRootDir: URL
    let coreScriptURL: URL
    let workerPythonPath: String
    private var currentProcess: Process?

    let whisperModels = [
        "mlx-community/whisper-large-v3-turbo",
        "mlx-community/whisper-large-v3-mlx",
        "mlx-community/whisper-medium-mlx"
    ]

    init() {
        let bundleURL = Bundle.main.bundleURL
        let root: URL
        if bundleURL.pathExtension == "app" {
            root = bundleURL.deletingLastPathComponent()
        } else {
            root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
        }
        self.appRootDir = root
        self.coreScriptURL = ConverterViewModel.resolveCoreScript(appRoot: root)
        self.outputDir = ConverterViewModel.resolveDefaultOutputDir(appRoot: root)
        self.workerPythonPath = ConverterViewModel.resolvePython(appRoot: root)
        self.statusText = "Sẵn sàng (Engine: \(URL(fileURLWithPath: workerPythonPath).lastPathComponent))"
    }

    static func resolveCoreScript(appRoot: URL) -> URL {
        let fm = FileManager.default
        let home = fm.homeDirectoryForCurrentUser
        var candidates: [URL] = [
            appRoot.appendingPathComponent("converter_core.py"),
        ]
        if let resURL = Bundle.main.resourceURL {
            candidates.append(resURL.appendingPathComponent("converter_core.py"))
        }
        for url in candidates where fm.fileExists(atPath: url.path) {
            return url
        }
        return appRoot.appendingPathComponent("converter_core.py")
    }

    static func resolveDefaultOutputDir(appRoot: URL) -> String {
        let fm = FileManager.default
        if appRoot.path == "/Applications" || !fm.isWritableFile(atPath: appRoot.path) {
            return fm.homeDirectoryForCurrentUser.appendingPathComponent("Downloads/Media2MD_Output").path
        }
        return appRoot.appendingPathComponent("_converted_output").path
    }

    static func resolvePython(appRoot: URL) -> String {
        let fm = FileManager.default
        let home = fm.homeDirectoryForCurrentUser
        let candidates = [
            appRoot.appendingPathComponent(".venv/bin/python").path,
            appRoot.appendingPathComponent("_scripts/.venv/bin/python").path,
            appRoot.deletingLastPathComponent().appendingPathComponent("_scripts/.venv/bin/python").path,
            home.appendingPathComponent(".media2md_venv/bin/python").path,
            "/opt/homebrew/bin/python3.12",
            "/opt/homebrew/bin/python3",
            "/usr/bin/python3"
        ]
        for path in candidates {
            if fm.isExecutableFile(atPath: path) {
                return path
            }
        }
        return "/usr/bin/python3"
    }

    func addFiles() {
        let panel = NSOpenPanel()
        panel.title = "Chọn file Video, Audio hoặc Tài liệu"
        panel.canChooseFiles = true
        panel.canChooseDirectories = false
        panel.allowsMultipleSelection = true
        if panel.runModal() == .OK {
            addURLs(panel.urls)
        }
    }

    func addFolder() {
        let panel = NSOpenPanel()
        panel.title = "Chọn thư mục chứa file cần chuyển đổi"
        panel.canChooseFiles = false
        panel.canChooseDirectories = true
        panel.allowsMultipleSelection = true
        if panel.runModal() == .OK {
            addURLs(panel.urls)
        }
    }

    func addURLs(_ urls: [URL]) {
        for url in urls {
            let p = url.path
            if !inputPaths.contains(p) {
                inputPaths.append(p)
            }
        }
    }

    func pasteFromClipboard() {
        if let str = NSPasteboard.general.string(forType: .string)?.trimmingCharacters(in: .whitespacesAndNewlines), !str.isEmpty {
            urlInput = str
        } else {
            appendLog("Clipboard hiện đang trống.")
        }
    }

    func addOnlineLinks() {
        let tokens = urlInput
            .components(separatedBy: CharacterSet.whitespacesAndNewlines)
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { $0.lowercased().hasPrefix("http://") || $0.lowercased().hasPrefix("https://") }
        if tokens.isEmpty {
            appendLog("Cảnh báo: Hãy dán link bắt đầu bằng https:// (YouTube, TikTok, Facebook...).")
            return
        }
        for link in tokens where !inputPaths.contains(link) {
            inputPaths.append(link)
        }
        urlInput = ""
    }

    func scanChannelLinks() {
        let raw = urlInput.trimmingCharacters(in: .whitespacesAndNewlines)
        guard raw.lowercased().hasPrefix("http://") || raw.lowercased().hasPrefix("https://") else {
            appendLog("Cảnh báo: Hãy dán link kênh YouTube, TikTok, Reels hoặc Playlist vào ô link trước khi quét.")
            return
        }
        isScanningChannel = true
        statusText = "Đang quét danh sách link từ kênh..."
        let limitLabel = channelMaxItems == 0 ? "tất cả" : "tối đa \(channelMaxItems)"
        appendLog("=== ĐANG QUÉT KÊNH (\(limitLabel) video): \(raw) ===")

        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: workerPythonPath)
        proc.arguments = [coreScriptURL.path, raw, "--list-links", "--max-items", String(channelMaxItems)]

        var env = ProcessInfo.processInfo.environment
        env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:" + (env["PATH"] ?? "/usr/bin:/bin")
        env["PYTHONUNBUFFERED"] = "1"
        proc.environment = env

        let pipe = Pipe()
        proc.standardOutput = pipe
        proc.standardError = pipe
        self.currentProcess = proc

        var addedCount = 0
        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty, let chunk = String(data: data, encoding: .utf8) else { return }
            DispatchQueue.main.async {
                guard let self = self else { return }
                for line in chunk.components(separatedBy: .newlines) where !line.isEmpty {
                    if line.hasPrefix("LINK\t") {
                        let link = String(line.dropFirst(5)).trimmingCharacters(in: .whitespacesAndNewlines)
                        if !link.isEmpty && !self.inputPaths.contains(link) {
                            self.inputPaths.append(link)
                            addedCount += 1
                            self.statusText = "Đã quét được \(addedCount) link..."
                        }
                    } else if line.hasPrefix("ERR\t") {
                        self.appendLog("LỖI QUÉT KÊNH: " + String(line.dropFirst(4)))
                    } else if line.hasPrefix("DONE\t") {
                        let total = String(line.dropFirst(5))
                        self.appendLog("Đã quét xong: tìm thấy \(total) video (đã thêm \(addedCount) link mới vào danh sách).")
                    }
                }
            }
        }

        proc.terminationHandler = { [weak self] _ in
            pipe.fileHandleForReading.readabilityHandler = nil
            DispatchQueue.main.async {
                guard let self = self else { return }
                self.currentProcess = nil
                self.isScanningChannel = false
                self.urlInput = ""
                self.statusText = "Quét xong kênh (\(addedCount) link mới)"
            }
        }

        do {
            try proc.run()
        } catch {
            self.isScanningChannel = false
            self.currentProcess = nil
            self.appendLog("LỖI QUÉT KÊNH: \(error.localizedDescription)")
        }
    }

    func exportLinksToFile() {
        let links = inputPaths.filter { $0.lowercased().hasPrefix("http://") || $0.lowercased().hasPrefix("https://") }
        guard !links.isEmpty else {
            appendLog("Chưa có link online nào trong danh sách để lưu.")
            return
        }
        let panel = NSSavePanel()
        panel.title = "Lưu danh sách link video"
        panel.nameFieldStringValue = "danh_sach_link_kenh.txt"
        if panel.runModal() == .OK, let url = panel.url {
            do {
                try (links.joined(separator: "\n") + "\n").write(to: url, atomically: true, encoding: .utf8)
                appendLog("Đã lưu \(links.count) link vào: \(url.path)")
            } catch {
                appendLog("Lỗi khi lưu file link: \(error.localizedDescription)")
            }
        }
    }

    func removePaths(_ paths: Set<String>) {
        inputPaths.removeAll { paths.contains($0) }
    }

    func clearInputs() {
        inputPaths.removeAll()
    }

    func chooseOutputDir() {
        let panel = NSOpenPanel()
        panel.title = "Chọn thư mục lưu file .md / .txt"
        panel.canChooseFiles = false
        panel.canChooseDirectories = true
        panel.canCreateDirectories = true
        panel.allowsMultipleSelection = false
        if panel.runModal() == .OK, let url = panel.url {
            outputDir = url.path
        }
    }

    func openOutputDir() {
        let url = URL(fileURLWithPath: outputDir)
        try? FileManager.default.createDirectory(at: url, withIntermediateDirectories: true)
        NSWorkspace.shared.open(url)
    }

    func startConversion() {
        guard !inputPaths.isEmpty else {
            appendLog("Cảnh báo: Anh hãy thêm ít nhất 1 file hoặc thư mục trước khi chạy.")
            return
        }
        guard FileManager.default.fileExists(atPath: coreScriptURL.path) else {
            appendLog("LỖI: Không tìm thấy converter_core.py tại \(coreScriptURL.path)")
            return
        }

        isRunning = true
        progress = 0.0
        statusText = "Đang chuyển đổi..."
        appendLog("=== BẮT ĐẦU CHUYỂN ĐỔI ===")
        appendLog("Thư mục lưu: \(outputDir)")

        var args: [String] = [coreScriptURL.path]
        args.append(contentsOf: inputPaths)
        args.append(contentsOf: ["-o", outputDir, "-f", outputFormat, "-l", language, "--model", whisperModel])
        if !includeTimestamps { args.append("--no-timestamps") }
        if !includeFrontmatter { args.append("--no-frontmatter") }
        if !preferCaptions { args.append("--no-captions") }
        if overwrite { args.append("--force") }

        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: workerPythonPath)
        proc.arguments = args

        var env = ProcessInfo.processInfo.environment
        env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:" + (env["PATH"] ?? "/usr/bin:/bin")
        env["PYTHONUNBUFFERED"] = "1"
        proc.environment = env

        let pipe = Pipe()
        proc.standardOutput = pipe
        proc.standardError = pipe
        self.currentProcess = proc

        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty, let chunk = String(data: data, encoding: .utf8) else { return }
            DispatchQueue.main.async {
                self?.handleOutputChunk(chunk)
            }
        }

        proc.terminationHandler = { [weak self] process in
            pipe.fileHandleForReading.readabilityHandler = nil
            DispatchQueue.main.async {
                guard let self = self else { return }
                self.currentProcess = nil
                self.isRunning = false
                if process.terminationStatus == 0 {
                    self.progress = 1.0
                    self.statusText = "Hoàn tất chuyển đổi!"
                    self.appendLog("=== HOÀN TẤT ===\n")
                } else {
                    self.statusText = "Đã dừng hoặc gặp lỗi (mã \(process.terminationStatus))"
                    self.appendLog("=== KẾT THÚC (mã \(process.terminationStatus)) ===\n")
                }
            }
        }

        do {
            try proc.run()
        } catch {
            self.isRunning = false
            self.currentProcess = nil
            self.statusText = "Không thể khởi chạy engine"
            self.appendLog("LỖI KHỞI CHẠY: \(error.localizedDescription)")
        }
    }

    func stopConversion() {
        if let proc = currentProcess, proc.isRunning {
            proc.terminate()
            appendLog("Đã gửi yêu cầu dừng tiến trình.")
        }
    }

    private func handleOutputChunk(_ chunk: String) {
        let lines = chunk.components(separatedBy: .newlines)
        for line in lines where !line.isEmpty {
            appendLog(line)
            if let range = line.range(of: #"^\[(\d+)/(\d+)\]"#, options: .regularExpression) {
                let token = String(line[range]).trimmingCharacters(in: CharacterSet(charactersIn: "[]"))
                let parts = token.split(separator: "/")
                if parts.count == 2, let cur = Double(parts[0]), let total = Double(parts[1]), total > 0 {
                    self.progress = min(1.0, cur / total)
                    self.statusText = "Đang xử lý \(Int(cur))/\(Int(total))..."
                }
            }
        }
    }

    private func appendLog(_ text: String) {
        if logs.isEmpty {
            logs = text
        } else {
            logs += "\n" + text
        }
    }
}

struct ContentView: View {
    @StateObject private var vm = ConverterViewModel()

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            // Header
            HStack(alignment: .center, spacing: 10) {
                if let iconPath = Bundle.main.path(forResource: "AppIcon", ofType: "icns"),
                   let nsImg = NSImage(contentsOfFile: iconPath) {
                    Image(nsImage: nsImg)
                        .resizable()
                        .scaledToFill()
                        .frame(width: 40, height: 40)
                        .clipShape(RoundedRectangle(cornerRadius: 9))
                } else {
                    Image(systemName: "doc.text.magnifyingglass")
                        .font(.system(size: 24, weight: .semibold))
                        .foregroundColor(.accentColor)
                }
                VStack(alignment: .leading, spacing: 2) {
                    Text("Media2MD Studio")
                        .font(.title2.bold())
                    Text("Chuyển Link YouTube/TikTok/Facebook, Video, Audio & Tài liệu (PDF & PDF Scan OCR/DOCX/XLSX/PPTX/HTML/CSV/SRT) sang .md & .txt")
                        .font(.caption)
                        .foregroundColor(.secondary)
                }
                Spacer()
            }

            // 1. Nguồn đầu vào
            GroupBox(label: Label("1. File, Thư mục hoặc Link Video Online (YouTube, TikTok, Facebook...)", systemImage: "folder.badge.plus")) {
                VStack(spacing: 8) {
                    HStack(spacing: 6) {
                        TextField("Dán link video hoặc link kênh YouTube, TikTok, Reels... (Cmd+V)", text: $vm.urlInput)
                            .textFieldStyle(.roundedBorder)
                            .onSubmit { vm.addOnlineLinks() }
                        Button("Dán") { vm.pasteFromClipboard() }
                        Button("+ Thêm Link") { vm.addOnlineLinks() }
                            .disabled(vm.isScanningChannel)
                        Button(vm.isScanningChannel ? "Đang quét..." : "Quét cả kênh") { vm.scanChannelLinks() }
                            .disabled(vm.isScanningChannel || vm.isRunning)
                        Picker("", selection: $vm.channelMaxItems) {
                            Text("20 link").tag(20)
                            Text("50 link").tag(50)
                            Text("100 link").tag(100)
                            Text("200 link").tag(200)
                            Text("Tất cả").tag(0)
                        }
                        .frame(width: 92)
                    }

                    HStack(spacing: 8) {
                        Button("+ Thêm File...") { vm.addFiles() }
                        Button("+ Thêm Thư mục...") { vm.addFolder() }
                        Button("Lưu DS Link") { vm.exportLinksToFile() }
                            .disabled(vm.inputPaths.isEmpty)
                        Button("Xoá mục chọn") {
                            vm.removePaths(vm.selectedPaths)
                            vm.selectedPaths.removeAll()
                        }
                        .disabled(vm.selectedPaths.isEmpty)
                        Button("Xoá tất cả") {
                            vm.clearInputs()
                            vm.selectedPaths.removeAll()
                        }
                        .disabled(vm.inputPaths.isEmpty)
                        Spacer()
                        Text("\(vm.inputPaths.count) mục")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }

                    ZStack {
                        List(vm.inputPaths, id: \.self, selection: $vm.selectedPaths) { path in
                            HStack(spacing: 6) {
                                let isOnline = path.lowercased().hasPrefix("http://") || path.lowercased().hasPrefix("https://")
                                let isDir = !isOnline && ((try? URL(fileURLWithPath: path).resourceValues(forKeys: [.isDirectoryKey]).isDirectory) ?? false)
                                Image(systemName: isOnline ? "link.circle.fill" : (isDir ? "folder.fill" : "doc.fill"))
                                    .foregroundColor(isOnline ? .orange : (isDir ? .blue : .secondary))
                                Text(path)
                                    .font(.system(size: 12, design: .monospaced))
                                    .lineLimit(1)
                                    .truncationMode(.middle)
                            }
                        }
                        .frame(minHeight: 115, maxHeight: 140)
                        .overlay(
                            RoundedRectangle(cornerRadius: 6)
                                .stroke(vm.isDropTargeted ? Color.accentColor : Color.gray.opacity(0.25), lineWidth: vm.isDropTargeted ? 2 : 1)
                        )

                        if vm.inputPaths.isEmpty {
                            Text("Kéo thả File / Thư mục vào đây hoặc bấm \"+ Thêm File...\"")
                                .font(.callout)
                                .foregroundColor(.secondary)
                                .allowsHitTesting(false)
                        }
                    }
                    .onDrop(of: [UTType.fileURL], isTargeted: $vm.isDropTargeted) { providers in
                        for provider in providers {
                            provider.loadItem(forTypeIdentifier: UTType.fileURL.identifier, options: nil) { item, _ in
                                if let data = item as? Data, let url = URL(dataRepresentation: data, relativeTo: nil) {
                                    DispatchQueue.main.async { vm.addURLs([url]) }
                                } else if let url = item as? URL {
                                    DispatchQueue.main.async { vm.addURLs([url]) }
                                }
                            }
                        }
                        return true
                    }
                }
                .padding(6)
            }

            // 2. Tuỳ chọn chuyển đổi
            GroupBox(label: Label("2. Tuỳ chọn đầu ra", systemImage: "slider.horizontal.3")) {
                VStack(alignment: .leading, spacing: 10) {
                    HStack {
                        Text("Thư mục lưu:")
                        TextField("", text: $vm.outputDir)
                            .textFieldStyle(.roundedBorder)
                            .font(.system(size: 12, design: .monospaced))
                        Button("Chọn...") { vm.chooseOutputDir() }
                        Button("Mở Finder") { vm.openOutputDir() }
                    }

                    HStack(spacing: 16) {
                        Picker("Định dạng:", selection: $vm.outputFormat) {
                            Text("Cả .md và .txt").tag("both")
                            Text("Chỉ Markdown (.md)").tag("md")
                            Text("Chỉ Plain Text (.txt)").tag("txt")
                        }
                        .frame(width: 210)

                        Picker("Ngôn ngữ:", selection: $vm.language) {
                            Text("Tiếng Việt (vi)").tag("vi")
                            Text("English (en)").tag("en")
                            Text("Tự động (auto)").tag("auto")
                        }
                        .frame(width: 195)

                        Picker("Whisper:", selection: $vm.whisperModel) {
                            ForEach(vm.whisperModels, id: \.self) { m in
                                Text(m.replacingOccurrences(of: "mlx-community/", with: "")).tag(m)
                            }
                        }
                    }

                    HStack(spacing: 16) {
                        Toggle("Ưu tiên phụ đề YouTube", isOn: $vm.preferCaptions)
                        Toggle("Mốc thời gian", isOn: $vm.includeTimestamps)
                        Toggle("YAML Frontmatter", isOn: $vm.includeFrontmatter)
                        Toggle("Ghi đè file cũ", isOn: $vm.overwrite)
                    }
                }
                .padding(6)
            }

            // 3. Điều khiển & Tiến trình
            HStack(spacing: 10) {
                Button(action: { vm.startConversion() }) {
                    Label("Bắt đầu chuyển đổi", systemImage: "play.fill")
                        .frame(minWidth: 150)
                }
                .buttonStyle(.borderedProminent)
                .disabled(vm.isRunning)

                Button(action: { vm.stopConversion() }) {
                    Label("Dừng", systemImage: "stop.fill")
                }
                .disabled(!vm.isRunning)

                ProgressView(value: vm.progress, total: 1.0)
                    .frame(maxWidth: .infinity)

                Text(vm.statusText)
                    .font(.caption)
                    .foregroundColor(.secondary)
                    .lineLimit(1)
            }

            // 4. Nhật ký chạy
            GroupBox(label: Label("3. Nhật ký xử lý thời gian thực", systemImage: "terminal")) {
                ScrollViewReader { proxy in
                    ScrollView {
                        Text(vm.logs.isEmpty ? "Chưa có nhật ký. Chọn file và bấm \"Bắt đầu chuyển đổi\"." : vm.logs)
                            .font(.system(size: 11.5, design: .monospaced))
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .textSelection(.enabled)
                            .padding(6)
                            .id("LOG_BOTTOM")
                    }
                    .frame(minHeight: 130)
                    .background(Color(NSColor.textBackgroundColor))
                    .cornerRadius(6)
                    .onChange(of: vm.logs) { _ in
                        proxy.scrollTo("LOG_BOTTOM", anchor: .bottom)
                    }
                }
                .padding(4)
            }
        }
        .padding(16)
        .frame(minWidth: 820, minHeight: 620)
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    var window: NSWindow!

    private func setupMainMenu() {
        let mainMenu = NSMenu()

        let appMenuItem = NSMenuItem()
        mainMenu.addItem(appMenuItem)
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "Thoát Media2MD Studio", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        appMenuItem.submenu = appMenu

        let editMenuItem = NSMenuItem()
        mainMenu.addItem(editMenuItem)
        let editMenu = NSMenu(title: "Edit")
        editMenu.addItem(withTitle: "Undo", action: Selector(("undo:")), keyEquivalent: "z")
        editMenu.addItem(withTitle: "Redo", action: Selector(("redo:")), keyEquivalent: "Z")
        editMenu.addItem(NSMenuItem.separator())
        editMenu.addItem(withTitle: "Cut", action: #selector(NSText.cut(_:)), keyEquivalent: "x")
        editMenu.addItem(withTitle: "Copy", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        editMenu.addItem(withTitle: "Paste", action: #selector(NSText.paste(_:)), keyEquivalent: "v")
        editMenu.addItem(withTitle: "Select All", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
        editMenuItem.submenu = editMenu

        NSApp.mainMenu = mainMenu
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        setupMainMenu()
        if let iconPath = Bundle.main.path(forResource: "AppIcon", ofType: "icns"),
           let iconImg = NSImage(contentsOfFile: iconPath) {
            NSApp.applicationIconImage = iconImg
        }

        let contentView = ContentView()
        let window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 860, height: 660),
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Media2MD Studio"
        window.center()
        window.contentView = NSHostingView(rootView: contentView)
        window.makeKeyAndOrderFront(nil)
        self.window = window

        NSApp.activate(ignoringOtherApps: true)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        return true
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.run()
