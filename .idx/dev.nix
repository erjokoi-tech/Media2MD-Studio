{ pkgs, ... }: {
  channel = "stable-24.05";
  packages = [
    pkgs.python312
    pkgs.ffmpeg
    pkgs.tesseract
  ];
  idx = {
    extensions = [
      "ms-python.python"
    ];
    workspace = {
      onCreate = {
        setup-venv = "python3 -m venv .venv && .venv/bin/pip install --upgrade pip && .venv/bin/pip install -r requirements_web.txt";
      };
    };
    previews = {
      enable = true;
      previews = {
        web = {
          command = [
            "sh"
            "-c"
            ".venv/bin/uvicorn web_app:app --host 0.0.0.0 --port $PORT"
          ];
          manager = "web";
        };
      };
    };
  };
}
