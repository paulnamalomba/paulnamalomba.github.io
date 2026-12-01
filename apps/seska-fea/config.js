// Public Supabase settings for the SESKA FEA app. Both values are safe to publish:
// the publishable (anon) key only allows what the database policies allow.
// Never put the service-role / secret key here.
window.SESKA_FEA_CONFIG = {
  supabaseUrl: "https://YOUR-PROJECT-REF.supabase.co",
  supabaseKey: "YOUR-PUBLISHABLE-OR-ANON-KEY",
  bucket: "seska-fea",
  signedUrlSeconds: 6 * 60 * 60,
};
