import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center px-4 py-24 text-center">
      <h1 className="text-4xl font-bold">App not found</h1>
      <p className="mt-4 text-zinc-600 dark:text-zinc-400">
        This app hasn&apos;t been analyzed yet, or the bundle ID is invalid.
      </p>
      <Button asChild className="mt-8">
        <Link href="/">Search for an app</Link>
      </Button>
    </main>
  );
}
