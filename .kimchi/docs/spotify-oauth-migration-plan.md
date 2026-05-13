# Spotify OAuth Migration Plan

## Problem
The current app uses `SpotifyClientCredentials` which only allows access to **public** data. When users try to access private playlists or collaborative playlists, Spotify returns "Valid user authentication required".

## Solution
Migrate to `SpotifyOAuth` (Authorization Code flow) which allows accessing user-specific data including:
- Private playlists (that the user owns or follows)
- Collaborative playlists

## Implementation Details

### 1. Update `.env.example`
Add `SPOTIFY_REDIRECT_URI` variable.

### 2. Update `src/spotify_client.py`

#### Changes:
1. Import `SpotifyOAuth` instead of `SpotifyClientCredentials`
2. Define required scopes:
   - `playlist-read-private` - Access user's private playlists
   - `playlist-read-collaborative` - Access user's collaborative playlists
3. Modify `SpotifyClient.__init__()`:
   - Read `SPOTIFY_REDIRECT_URI` from environment
   - Use `SpotifyOAuth` with:
     - `client_id`
     - `client_secret`
     - `redirect_uri`
     - `scope` (space-separated scopes)
     - `cache_path=".cache"` (for token caching)
     - `open_browser=False` (Streamlit handles UI)
4. Add `get_auth_url()` method to generate the authorization URL
5. Add `is_authenticated()` method to check if we have a valid token

### 3. Update `app.py`

#### Changes:
1. Add `SPOTIFY_REDIRECT_URI` to required env vars check
2. Add OAuth state management to session_state:
   - `spotify_authenticated`
   - `spotify_auth_url`
3. Add authentication UI:
   - If not authenticated, show "Login with Spotify" button
   - Link to Spotify OAuth URL
4. Handle OAuth callback via `st.query_params`:
   - Check for `code` parameter in URL
   - Exchange code for token using spotipy
5. After authentication, proceed with normal app flow

### 4. Token Caching
- Spotipy's `SpotifyOAuth` automatically caches tokens in `.cache`
- On app restart, it will use the cached token if still valid
- Token refresh happens automatically

## Files to Modify
1. `.env.example` - Add redirect URI
2. `src/spotify_client.py` - Switch to OAuth
3. `app.py` - Add OAuth flow UI

## Spotify Developer Dashboard Setup
User must add the redirect URI to their app:
- Go to https://developer.spotify.com/dashboard
- Select the app
- Click "Edit Settings"
- Add `http://127.0.0.1:8888/callback` to "Redirect URIs"
- Save

## Testing Steps
1. Add `SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback` to `.env`
2. Run app: `streamlit run app.py`
3. App should show "Login with Spotify" button
4. Click button → Spotify login page
5. Authorize app → Redirect back to localhost
6. App should now have user authentication
7. Can access private playlists
