"""Print an artist's monthly listeners and the play counts of their releases.

Run:  STREAMCLOUT_API_KEY=sc_your_key python play_counts.py 3TVXtAsR1Inumwj472S9r4
Uses 2 requests of your daily quota.
"""

import sys

from streamclout import Client, NotFoundError

artist_id = sys.argv[1] if len(sys.argv) > 1 else "3TVXtAsR1Inumwj472S9r4"  # Drake
sc = Client()

try:
    artist = sc.get_artist(artist_id)
except NotFoundError:
    sys.exit(f"No artist with ID {artist_id}")

print(f"{artist['name']}: {artist['monthly_listeners']:,} monthly listeners")
for release in sc.get_discography(artist_id)["albums"][:10]:
    streams = release.get("total_streams")
    print(f"  {release['name']}: {f'{streams:,}' if streams else '-'} streams")

print(f"Requests left today: {sc.last_rate_limit.remaining if sc.last_rate_limit else 'unknown'}")
