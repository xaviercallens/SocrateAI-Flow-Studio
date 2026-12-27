#!/usr/bin/env node
// One-time setup: opens the dedicated Chrome profile on Flow so the user can sign in by hand.
import { FLOW_URL, PROFILE_DIR, getFlowPage, openFlowUrl } from "./chrome.js";

const target = process.argv[2] ?? process.env.FLOW_MCP_URL;
const isFlowUrl = (url: string): boolean => /^https:\/\/flow\.google\.com(\/|$)/i.test(url);

const page = target && isFlowUrl(target) ? await openFlowUrl(target) : await getFlowPage();
if (target && !isFlowUrl(target)) {
  console.warn(`Ignoring non-Flow URL "${target}"; using ${FLOW_URL}`);
}
await page.bringToFront();
console.log(`Chrome is open on ${page.url()}`);
console.log(`Profile: ${PROFILE_DIR}`);
console.log("Sign in to Google in that window, then open or create a Flow project. The session is kept for next time.");
process.exit(0);
