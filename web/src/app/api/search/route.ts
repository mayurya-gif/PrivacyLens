import { NextRequest, NextResponse } from "next/server";
import { searchItunesApps } from "@/lib/itunes";

export async function GET(request: NextRequest) {
  const q = request.nextUrl.searchParams.get("q")?.trim();

  if (!q || q.length < 1) {
    return NextResponse.json(
      { error: "invalid_query", message: "Query parameter q is required." },
      { status: 400 }
    );
  }

  if (q.length > 200) {
    return NextResponse.json(
      { error: "invalid_query", message: "Query is too long." },
      { status: 400 }
    );
  }

  try {
    const results = await searchItunesApps(q);
    return NextResponse.json(results);
  } catch {
    return NextResponse.json(
      { error: "search_failed", message: "Could not search the App Store." },
      { status: 502 }
    );
  }
}
