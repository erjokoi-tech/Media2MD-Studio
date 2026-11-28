# Cấu hình môi trường cho Firebase Studio (Project IDX)
{ pkgs, ... }: {
  channel = "stable-24.05";
  packages = [
    pkgs.python312
    pkgs.ffmpeg
  ];
  idx = {
    extensions = [ "ms-python.python" ];
    workspace = {
      onCreate = {
        install = "python3 -m venv .venv && .venv/bin/pip install -r requirements_web.txt";
      };
    };
    previews = {
      enable = true;
      previews = {
        web = {
          command = [ ".venv/bin/uvicorn" "web_app:app" "--host" "0.0.0.0" "--port" "$PORT" ];
          manager = "web";
        };
      };
    };
  };
}
