import SwiftUI
import UIKit

/// UIKit-backed vertical scroll container. Use for pushed detail screens when the
/// navigation root is also scrollable — nested SwiftUI List/ScrollView often breaks scrolling.
struct VerticalScrollContainer<Content: View>: UIViewControllerRepresentable {
    @ViewBuilder var content: () -> Content

    func makeUIViewController(context: Context) -> VerticalScrollViewController<Content> {
        VerticalScrollViewController(rootView: content())
    }

    func updateUIViewController(_ controller: VerticalScrollViewController<Content>, context: Context) {
        controller.update(rootView: content())
    }
}

final class VerticalScrollViewController<Content: View>: UIViewController {
    private let scrollView = UIScrollView()
    private var hostingController: UIHostingController<Content>?
    private var rootView: Content
    private var didInstallContent = false

    init(rootView: Content) {
        self.rootView = rootView
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    func update(rootView: Content) {
        self.rootView = rootView
        hostingController?.rootView = rootView
        if didInstallContent {
            updateScrollContentSize()
        }
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .systemGroupedBackground

        scrollView.alwaysBounceVertical = true
        scrollView.showsVerticalScrollIndicator = true
        scrollView.keyboardDismissMode = .interactive
        scrollView.backgroundColor = .systemGroupedBackground
        scrollView.translatesAutoresizingMaskIntoConstraints = false

        view.addSubview(scrollView)
        NSLayoutConstraint.activate([
            scrollView.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            scrollView.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            scrollView.topAnchor.constraint(equalTo: view.topAnchor),
            scrollView.bottomAnchor.constraint(equalTo: view.bottomAnchor),
        ])

        installContentIfNeeded()
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        updateScrollContentSize()
    }

    private func installContentIfNeeded() {
        guard !didInstallContent else { return }
        didInstallContent = true

        let host = UIHostingController(rootView: rootView)
        host.view.backgroundColor = .clear
        if #available(iOS 16.4, *) {
            host.sizingOptions = [.intrinsicContentSize]
        }
        hostingController = host

        addChild(host)
        scrollView.addSubview(host.view)
        host.didMove(toParent: self)

        host.view.translatesAutoresizingMaskIntoConstraints = false
        NSLayoutConstraint.activate([
            host.view.leadingAnchor.constraint(equalTo: scrollView.contentLayoutGuide.leadingAnchor),
            host.view.trailingAnchor.constraint(equalTo: scrollView.contentLayoutGuide.trailingAnchor),
            host.view.topAnchor.constraint(equalTo: scrollView.contentLayoutGuide.topAnchor),
            host.view.bottomAnchor.constraint(equalTo: scrollView.contentLayoutGuide.bottomAnchor),
            host.view.widthAnchor.constraint(equalTo: scrollView.frameLayoutGuide.widthAnchor),
        ])
    }

    private func updateScrollContentSize() {
        guard let hostView = hostingController?.view else { return }
        hostView.setNeedsLayout()
        hostView.layoutIfNeeded()

        let targetWidth = scrollView.bounds.width
        guard targetWidth > 0 else { return }

        let fittingSize = hostView.systemLayoutSizeFitting(
            CGSize(width: targetWidth, height: UIView.layoutFittingCompressedSize.height),
            withHorizontalFittingPriority: .required,
            verticalFittingPriority: .fittingSizeLevel
        )
        scrollView.contentSize = CGSize(width: targetWidth, height: max(fittingSize.height, scrollView.bounds.height + 1))
    }
}
