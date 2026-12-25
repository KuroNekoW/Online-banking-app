{{flutter_js}}
{{flutter_build_config}}

(() => {
  "use strict";

  const bootstrapScript = document.currentScript;

  const nonce = bootstrapScript
    ? bootstrapScript.nonce
    : "";

  const hasServerNonce =
    typeof nonce === "string" &&
    /^[a-f0-9]{32}$/i.test(nonce);

  const loaderOptions = {
    config: {}
  };

  if (hasServerNonce) {
    loaderOptions.nonce = nonce;
    loaderOptions.config.nonce = nonce;
  }

  _flutter.loader.load(loaderOptions);
})();