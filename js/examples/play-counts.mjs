// Print an artist's monthly listeners and the play counts of their releases.
//
// Run:  STREAMCLOUT_API_KEY=sc_your_key node play-counts.mjs 3TVXtAsR1Inumwj472S9r4
// Uses 2 requests of your daily quota.
import { Client, NotFoundError } from "streamclout";

const artistId = process.argv[2] ?? "3TVXtAsR1Inumwj472S9r4"; // Drake
const sc = new Client();
const fmt = (n) => (n ? n.toLocaleString("en-US") : "-");

try {
  const artist = await sc.getArtist(artistId);
  console.log(`${artist.name}: ${fmt(artist.monthly_listeners)} monthly listeners`);
  const { albums } = await sc.getDiscography(artistId);
  for (const release of albums.slice(0, 10)) console.log(`  ${release.name}: ${fmt(release.total_streams)} streams`);
  console.log(`Requests left today: ${sc.lastRateLimit?.remaining ?? "unknown"}`);
} catch (err) {
  if (err instanceof NotFoundError) console.error(`No artist with ID ${artistId}`);
  else throw err;
}
