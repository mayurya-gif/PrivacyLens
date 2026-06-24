// Features/Onboarding/OnboardingView.swift
// Three-step onboarding: breach check → first scan → action centre intro.
// Phase 24A — PrivacyLens

import SwiftUI

enum OnboardingStep {
    case breach, scan, action, complete
}

struct OnboardingView: View {
    @State private var step: OnboardingStep = .breach
    @State private var email = ""
    @State private var breachResult: BreachSummary?
    @State private var isLoading = false
    @AppStorage("privacylens.onboardingComplete") private var onboardingComplete = false

    var body: some View {
        NavigationStack {
            switch step {
            case .breach:
                OnboardingBreachStep(
                    email: $email,
                    breachResult: $breachResult,
                    isLoading: $isLoading,
                    onContinue: { step = .scan }
                )
            case .scan:
                OnboardingScanStep(onContinue: { step = .action })
            case .action:
                OnboardingActionStep(onContinue: { step = .complete })
            case .complete:
                OnboardingCompleteStep(onDismiss: { onboardingComplete = true })
            }
        }
    }
}

struct OnboardingBreachStep: View {
    @Binding var email: String
    @Binding var breachResult: BreachSummary?
    @Binding var isLoading: Bool
    let onContinue: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            Spacer()

            Image(systemName: "envelope.badge.shield.half.filled")
                .font(.system(size: 72))
                .foregroundStyle(
                    LinearGradient(
                        colors: [Color(hex: "#FF3B30"), Color(hex: "#FF9500")],
                        startPoint: .topLeading,
                        endPoint: .bottomTrailing
                    )
                )
                .padding(.bottom, 28)

            Text("Has your data been exposed?")
                .font(.system(size: 28, weight: .bold, design: .rounded))
                .multilineTextAlignment(.center)
                .padding(.horizontal, DS.pagePadding)

            Text("Enter your email to check against known data breaches. We store only a secure hash — never your actual email address.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, DS.pagePadding)
                .padding(.top, 12)

            Spacer().frame(height: 36)

            VStack(spacing: 12) {
                TextField("your@email.com", text: $email)
                    .keyboardType(.emailAddress)
                    .textContentType(.emailAddress)
                    .autocapitalization(.none)
                    .disableAutocorrection(true)
                    .padding()
                    .background(Color(.secondarySystemGroupedBackground))
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .padding(.horizontal, DS.pagePadding)

                if let result = breachResult {
                    HStack(spacing: 12) {
                        Image(systemName: result.breachCount > 0
                              ? "exclamationmark.triangle.fill"
                              : "checkmark.shield.fill")
                            .foregroundStyle(result.breachCount > 0
                                ? Color(hex: "#FF3B30")
                                : Color(hex: "#34C759"))
                        VStack(alignment: .leading, spacing: 2) {
                            Text(result.breachCount > 0
                                 ? "\(result.breachCount) breach\(result.breachCount == 1 ? "" : "es") found"
                                 : "No known breaches")
                                .font(DS.captionFont.weight(.semibold))
                            Text(result.emailMasked)
                                .font(.system(size: 11))
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                    }
                    .padding(DS.cardPadding)
                    .background(Color(.secondarySystemGroupedBackground))
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .padding(.horizontal, DS.pagePadding)
                }

                Button {
                    if breachResult != nil {
                        onContinue()
                    } else {
                        Task { await checkBreaches() }
                    }
                } label: {
                    HStack {
                        if isLoading {
                            ProgressView()
                                .progressViewStyle(.circular)
                                .tint(.white)
                        } else {
                            Text(breachResult != nil ? "Continue" : "Check my email")
                                .fontWeight(.semibold)
                        }
                    }
                    .frame(maxWidth: .infinity)
                    .padding()
                    .background(Color(hex: "#007AFF"))
                    .foregroundStyle(.white)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
                }
                .disabled(email.isEmpty || isLoading)
                .padding(.horizontal, DS.pagePadding)

                Button("Skip for now", action: onContinue)
                    .font(DS.captionFont)
                    .foregroundStyle(.secondary)
            }

            Spacer()

            OnboardingProgressDots(current: 0, total: 3)
                .padding(.bottom, 24)
        }
        .background(Color(.systemGroupedBackground).ignoresSafeArea())
    }

    private func checkBreaches() async {
        guard !email.isEmpty else { return }
        isLoading = true
        defer { isLoading = false }
        let token = DeviceTokenStore.shared.token
        breachResult = try? await APIClient.shared.registerEmailForBreaches(
            email: email,
            deviceToken: token
        )
    }
}

struct OnboardingScanStep: View {
    let onContinue: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            Spacer()

            Image(systemName: "magnifyingglass.circle.fill")
                .font(.system(size: 72))
                .foregroundStyle(Color(hex: "#007AFF"))
                .padding(.bottom, 28)

            Text("Check your first app")
                .font(.system(size: 28, weight: .bold, design: .rounded))
                .multilineTextAlignment(.center)
                .padding(.horizontal, DS.pagePadding)

            Text("Search for any app you use every day and see our privacy assessment.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, DS.pagePadding)
                .padding(.top, 12)

            Spacer().frame(height: 32)

            NavigationLink(destination: SearchView()) {
                HStack {
                    Image(systemName: "magnifyingglass")
                        .foregroundStyle(.secondary)
                    Text("Search any app...")
                        .foregroundStyle(.secondary)
                    Spacer()
                }
                .padding()
                .background(Color(.secondarySystemGroupedBackground))
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .padding(.horizontal, DS.pagePadding)
            }
            .buttonStyle(.plain)

            Spacer().frame(height: 16)

            Button(action: onContinue) {
                Text("Skip — I'll search later")
                    .frame(maxWidth: .infinity)
                    .padding()
                    .background(Color(hex: "#007AFF"))
                    .foregroundStyle(.white)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
            }
            .padding(.horizontal, DS.pagePadding)

            Spacer()

            OnboardingProgressDots(current: 1, total: 3)
                .padding(.bottom, 24)
        }
        .background(Color(.systemGroupedBackground).ignoresSafeArea())
    }
}

struct OnboardingActionStep: View {
    let onContinue: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            Spacer()

            Image(systemName: "checklist.checked")
                .font(.system(size: 72))
                .foregroundStyle(Color(hex: "#34C759"))
                .padding(.bottom, 28)

            Text("We'll tell you what to do")
                .font(.system(size: 28, weight: .bold, design: .rounded))
                .multilineTextAlignment(.center)
                .padding(.horizontal, DS.pagePadding)

            Text("PrivacyLens doesn't just grade apps — it gives you specific steps to reduce your exposure.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, DS.pagePadding)
                .padding(.top, 12)

            Spacer().frame(height: 32)

            VStack(spacing: 10) {
                ForEach([
                    ("shield.lefthalf.filled", "Weekly privacy digest", "What changed across your apps"),
                    ("chart.line.uptrend.xyaxis", "Privacy score progress", "Watch your exposure decrease"),
                    ("bell.badge.fill", "New app alerts", "Grade new apps before you install"),
                ], id: \.0) { icon, title, subtitle in
                    HStack(spacing: 14) {
                        Image(systemName: icon)
                            .font(.system(size: 20))
                            .foregroundStyle(Color(hex: "#007AFF"))
                            .frame(width: 32)
                        VStack(alignment: .leading, spacing: 2) {
                            Text(title)
                                .font(DS.captionFont.weight(.semibold))
                            Text(subtitle)
                                .font(.system(size: 11))
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                    }
                    .padding(DS.cardPadding)
                    .background(Color(.secondarySystemGroupedBackground))
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                }
            }
            .padding(.horizontal, DS.pagePadding)

            Spacer().frame(height: 24)

            Button(action: onContinue) {
                Text("Get started")
                    .frame(maxWidth: .infinity)
                    .padding()
                    .fontWeight(.semibold)
                    .background(Color(hex: "#007AFF"))
                    .foregroundStyle(.white)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
            }
            .padding(.horizontal, DS.pagePadding)

            Spacer()
            OnboardingProgressDots(current: 2, total: 3)
                .padding(.bottom, 24)
        }
        .background(Color(.systemGroupedBackground).ignoresSafeArea())
    }
}

struct OnboardingCompleteStep: View {
    let onDismiss: () -> Void

    var body: some View {
        VStack(spacing: 28) {
            Spacer()
            Image(systemName: "checkmark.seal.fill")
                .font(.system(size: 80))
                .foregroundStyle(Color(hex: "#34C759"))
            Text("You're set up")
                .font(.system(size: 32, weight: .bold, design: .rounded))
            Text("PrivacyLens is monitoring your apps and checking for breaches. Check back weekly for your privacy digest.")
                .font(DS.bodyFont)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
                .padding(.horizontal, DS.pagePadding)
            Button(action: onDismiss) {
                Text("Go to PrivacyLens")
                    .frame(maxWidth: .infinity)
                    .padding()
                    .fontWeight(.semibold)
                    .background(Color(hex: "#007AFF"))
                    .foregroundStyle(.white)
                    .clipShape(RoundedRectangle(cornerRadius: 14))
            }
            .padding(.horizontal, DS.pagePadding)
            Spacer()
        }
        .background(Color(.systemGroupedBackground).ignoresSafeArea())
    }
}

struct OnboardingProgressDots: View {
    let current: Int
    let total: Int

    var body: some View {
        HStack(spacing: 6) {
            ForEach(0..<total, id: \.self) { i in
                Capsule()
                    .fill(i == current
                          ? Color(hex: "#007AFF")
                          : Color(.tertiaryLabel))
                    .frame(width: i == current ? 20 : 6, height: 6)
                    .animation(.spring(duration: 0.3), value: current)
            }
        }
    }
}
