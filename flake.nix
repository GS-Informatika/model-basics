{
  description = "Informatika - úvod do AI modelů (beamer + lokální dema)";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};
        tex = pkgs.texliveSmall.withPackages (ps: with ps; [
          latexmk cm-super beamer booktabs
        ]);

        slides = pkgs.stdenvNoCC.mkDerivation {
          pname = "model-basics";
          version = "2026";
          src = pkgs.lib.fileset.toSource {
            root = ./.;
            fileset = pkgs.lib.fileset.unions [
              ./main.tex
              ./.latexmkrc
              ./figures
              ./demos/comfy/input/boss.png
            ];
          };
          nativeBuildInputs = [ tex ];
          buildPhase = ''
            runHook preBuild
            export HOME="$TMPDIR"
            latexmk -halt-on-error main.tex
            runHook postBuild
          '';
          installPhase = ''
            runHook preInstall
            install -Dm444 main.pdf "$out/model-basics.pdf"
            runHook postInstall
          '';
        };
      in
      {
        packages.default = slides;

        devShells.default = pkgs.mkShell {
          packages = with pkgs; [
            tex texlab ollama curl jq python312 uv nodejs_24 git
          ];
        };
      });
}
