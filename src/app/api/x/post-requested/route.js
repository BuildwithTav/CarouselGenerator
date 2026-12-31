import { supabaseAdmin } from "@/lib/dashboard";
import { postItemToX, xAppConfigured } from "@/lib/twitterApi";
import { logGenerationError, friendlyError } from "@/lib/genLog";

export const maxDuration = 30;
export const dynamic = "force-dynamic";
export const fetchCache = "force-no-store";

// "Send one now" from a Claude chat, which has no dashboard passphrase. The
// permission is in the database: a ready X post whose `idea` starts with this
// marker, which only someone with database access can set. Calling this
// without one does nothing, so the route itself needs no key.
const MARKER = "POST NOW · ";

export async function POST() {
  if (!xAppConfigured()) return Response.json({ error: "Twitter API keys are not set" }, { status: 500 });
  const supabase = supabaseAdmin();
  const { data: item, error } = await supabase
    .from("content_items")
    .select("*, brands(*)")
    .eq("status", "ready")
    .eq("needs_photo", false)
    .is("posted_twitter_at", null)
    .contains("platforms", ["twitter"])
    .like("idea", `${MARKER}%`)
    .limit(1)
    .maybeSingle();
  if (error) return Response.json({ error: "Couldn't load the queue" }, { status: 500 });
  if (!item || item.brands?.x_auto_post_paused) return Response.json({ posted: false });

  // Take the marker off first, so two calls at once can't send it twice.
  const { data: claimed } = await supabase
    .from("content_items")
    .update({ idea: item.idea.slice(MARKER.length) })
    .eq("id", item.id)
    .eq("idea", item.idea)
    .select("id");
  if (!claimed?.length) return Response.json({ posted: false });

  try {
    await postItemToX(supabase, item, item.brands);
    return Response.json({ posted: true });
  } catch (e) {
    await logGenerationError(item.brand_id, "post-now", item.id, e.message);
    return Response.json({ posted: false, error: friendlyError(e.message) }, { status: 502 });
  }
}
