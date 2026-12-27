{
  description = "Compose research notebook operations over dated Markdown files";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs =
    { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "aarch64-darwin"
        "x86_64-darwin"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      packages = forAllSystems (pkgs: rec {
        nb = pkgs.python3Packages.buildPythonApplication {
          pname = "nb-notebook";
          version = (builtins.fromTOML (builtins.readFile ./pyproject.toml)).project.version;
          pyproject = true;
          src = ./.;
          build-system = [ pkgs.python3Packages.hatchling ];
          dependencies = [ pkgs.python3Packages.pyyaml ];
          doCheck = false;
          doInstallCheck = true;
          nativeInstallCheckInputs = [ pkgs.git ];
          installCheckPhase = ''
            runHook preInstallCheck
            PATH="$out/bin:$PATH" python -m unittest discover -s tests
            runHook postInstallCheck
          '';
          meta.mainProgram = "nb";
        };
        default = nb;
      });

      checks = forAllSystems (pkgs: {
        nb = self.packages.${pkgs.stdenv.hostPlatform.system}.nb;
      });
    };
}
