import { AlertTriangle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import type { Discrepancy, PolicySignals } from "@/lib/types";

interface PolicyFlagsProps {
  signals?: PolicySignals;
  discrepancies?: Discrepancy[];
}

function SignalRow({
  label,
  value,
  isRisk,
}: {
  label: string;
  value: string;
  isRisk: boolean;
}) {
  return (
    <div className="flex items-center justify-between py-3">
      <span className="text-sm">{label}</span>
      <span className={`text-sm font-medium ${isRisk ? "text-red-500" : ""}`}>{value}</span>
    </div>
  );
}

export function PolicyFlags({ signals, discrepancies = [] }: PolicyFlagsProps) {
  const critical = discrepancies.filter((d) => d.severity === "critical");

  return (
    <div className="space-y-6">
      {critical.length > 0 && (
        <Card className="border-red-200 bg-red-50 dark:border-red-900/50 dark:bg-red-950/20">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-red-600 dark:text-red-400">
              <AlertTriangle className="h-5 w-5" />
              Privacy inconsistencies detected
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {critical.map((d, i) => (
              <p key={i} className="text-sm text-zinc-600 dark:text-zinc-400">
                {d.description}
              </p>
            ))}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Privacy policy signals</CardTitle>
        </CardHeader>
        <CardContent>
          {signals ? (
            <>
              <SignalRow
                label="Sells your data"
                value={signals.sellsData ? "Yes" : "No"}
                isRisk={!!signals.sellsData}
              />
              <Separator />
              <SignalRow
                label="Data retention"
                value={signals.retentionPeriod ?? "Not stated"}
                isRisk={signals.retentionPeriod === "indefinitely"}
              />
              <Separator />
              <SignalRow
                label="Opt-out available"
                value={signals.hasOptOut ? "Yes" : "No"}
                isRisk={!signals.hasOptOut}
              />
              <Separator />
              <SignalRow
                label="International transfers"
                value={signals.transfersInternationally ? "Yes" : "No"}
                isRisk={!!signals.transfersInternationally}
              />

              {signals.namedThirdParties && signals.namedThirdParties.length > 0 && (
                <>
                  <Separator />
                  <div className="py-3">
                    <p className="mb-2 text-xs uppercase tracking-wide text-zinc-500">
                      Named third parties
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {signals.namedThirdParties.map((party) => (
                        <Badge key={party} variant="secondary">
                          {party}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {signals.redFlags && signals.redFlags.length > 0 && (
                <>
                  <Separator />
                  <div className="py-3">
                    <p className="mb-2 text-xs uppercase tracking-wide text-zinc-500">Red flags</p>
                    <ul className="space-y-2">
                      {signals.redFlags.map((flag) => (
                        <li
                          key={flag}
                          className="flex items-start gap-2 text-sm text-red-500"
                        >
                          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                          {flag}
                        </li>
                      ))}
                    </ul>
                  </div>
                </>
              )}
            </>
          ) : (
            <p className="text-sm text-zinc-500">No policy analysis available yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
