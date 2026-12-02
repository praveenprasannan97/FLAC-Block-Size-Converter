#!/usr/bin/env python3

import os
import re
import shutil
import subprocess
import sys


def find_flac_files(root_folder):
    flac_files = []
    for dirpath, dirnames, filenames in os.walk(root_folder):
        # Don't scan our own working folders
        dirnames[:] = [
            d for d in dirnames
            if d not in ("Converted", "temp")
        ]
        for filename in filenames:
            if filename.lower().endswith(".flac"):
                full_path = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(full_path, root_folder)
                flac_files.append((rel_path, full_path))
    return sorted(flac_files, key=lambda item: item[0].lower())


def find_imagemagick():
    """Return commands for ImageMagick 7 or ImageMagick 6."""
    magick = shutil.which("magick")
    if magick:
        return {
            "identify": [magick, "identify"],
            "convert": [magick],
        }

    identify = shutil.which("identify")
    convert = shutil.which("convert")
    if identify and convert:
        return {
            "identify": [identify],
            "convert": [convert],
        }

    return None


def check_dependencies():
    missing = [
        name for name in ("flac", "metaflac")
        if shutil.which(name) is None
    ]
    imagemagick = find_imagemagick()

    if missing or imagemagick is None:
        print("Missing required Linux command-line tools:")
        for name in missing:
            print(f"  - {name}")
        if imagemagick is None:
            print("  - ImageMagick (magick, or identify + convert)")
        print("\nOn Debian/Ubuntu, install them with:")
        print("  sudo apt install flac imagemagick")
        return None

    return imagemagick


def get_block_size(full_path):
    try:
        result = subprocess.run(
            ["metaflac", "--show-max-blocksize", full_path],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        return f"Error: {e}"


def get_block_size_choice():
    options = {"1": "2048", "2": "4096", "3": "4608", "4": "8192"}
    default = "4608"

    print("Select FLAC block size (Default 4608, suitable for many audio players)")
    print("1) 2048")
    print("2) 4096")
    print("3) 4608")
    print("4) 8192")
    choice = input("Enter choice [1-4]: ").strip()

    return options.get(choice, default)


def get_compression_level_choice():
    options = {"1": "0", "2": "2", "3": "5", "4": "8"}
    default = "8"

    print("\nSelect FLAC compression level (Default 8, for smallest files)")
    print("1) 0")
    print("2) 2")
    print("3) 5")
    print("4) 8")
    choice = input("Enter choice [1-4]: ").strip()

    return options.get(choice, default)


def clear_temp_folder(temp_folder):
    for item in os.listdir(temp_folder):
        item_path = os.path.join(temp_folder, item)
        if os.path.isfile(item_path) or os.path.islink(item_path):
            os.remove(item_path)
        elif os.path.isdir(item_path):
            shutil.rmtree(item_path)


# Labels of commands/steps that failed for the file currently being processed
FAILED_STEPS = []


def run(cmd, label=None, silent_fail=False):
    """Run a command and return its result without raising on command failure."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as e:
        result = subprocess.CompletedProcess(
            cmd, 127, stdout="", stderr=str(e)
        )

    if result.returncode != 0 and not silent_fail:
        FAILED_STEPS.append(label or cmd[0])
        tag = f" [{label}]" if label else ""
        print(
            f"  !! Command failed{tag} "
            f"(exit code {result.returncode}): {' '.join(cmd)}"
        )
        if result.stderr.strip():
            print(f"     stderr: {result.stderr.strip()}")
        elif result.stdout.strip():
            print(f"     stdout: {result.stdout.strip()}")

    return result


def get_tag_values(source_flac, tag_name):
    """
    Read all occurrences of one tag from the original FLAC.
    Continuation lines are retained for multi-line values such as lyrics.
    """
    result = run(
        ["metaflac", f"--show-tag={tag_name}", source_flac],
        label=f"show tag {tag_name}",
    )
    output = result.stdout.replace("\r\n", "\n")

    start_pattern = re.compile(
        rf"^{re.escape(tag_name)}=",
        re.IGNORECASE,
    )
    values = []
    current = None

    for line in output.split("\n"):
        if start_pattern.match(line):
            if current is not None:
                values.append(current)
            current = line.split("=", 1)[1]
        elif current is not None:
            current += "\n" + line

    if current is not None:
        values.append(current)

    return [value.rstrip("\n") for value in values]


def get_tag_names(source_flac):
    """
    List tag names directly from the source FLAC.
    No tags text file is created.
    """
    result = run(
        ["metaflac", "--export-tags-to=-", source_flac],
        label="read tag names",
    )
    if result.returncode != 0:
        return []

    tag_names = []
    seen = set()
    tag_pattern = re.compile(r"^([A-Za-z0-9_]+)=")

    for line in result.stdout.replace("\r\n", "\n").split("\n"):
        match = tag_pattern.match(line)
        if match:
            name = match.group(1).upper()
            if name not in seen:
                seen.add(name)
                tag_names.append(name)

    return tag_names


def encode_flac_direct(source_flac, destination_flac, compression_level, block_size):
    """
    Decode FLAC to stdout and pipe the raw audio directly into the FLAC encoder.
    No intermediate WAV file is created.
    """
    decode_cmd = ["flac", "-d", "-c", source_flac]
    encode_cmd = [
        "flac",
        f"-{compression_level}",
        f"--blocksize={block_size}",
        "-o",
        destination_flac,
        "-",
    ]

    decoder = None
    encoder = None

    try:
        decoder = subprocess.Popen(
            decode_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        encoder = subprocess.Popen(
            encode_cmd,
            stdin=decoder.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        # Allow the encoder to receive EOF when the decoder finishes.
        decoder.stdout.close()

        encode_stdout, encode_stderr = encoder.communicate()
        decode_stderr = decoder.stderr.read()
        decode_returncode = decoder.wait()

        errors = []
        if decode_returncode != 0:
            errors.append(
                "FLAC decode failed "
                f"(exit code {decode_returncode}): "
                f"{decode_stderr.decode('utf-8', errors='replace').strip()}"
            )
        if encoder.returncode != 0:
            errors.append(
                "FLAC encode failed "
                f"(exit code {encoder.returncode}): "
                f"{encode_stderr.decode('utf-8', errors='replace').strip()}"
            )

        if errors:
            FAILED_STEPS.append("direct FLAC re-encode")
            for error in errors:
                print(f"  !! {error}")
            return False

        return os.path.exists(destination_flac)

    except FileNotFoundError as e:
        FAILED_STEPS.append("direct FLAC re-encode")
        print(f"  !! Could not start FLAC command: {e}")
        return False
    finally:
        for process in (decoder, encoder):
            if process is not None and process.poll() is None:
                process.kill()
                process.wait()


def process_cover(source_flac, temp_folder, destination_flac, imagemagick):
    cover_path = os.path.join(temp_folder, "cover")
    cover_resized_path = os.path.join(temp_folder, "cover_resized.jpg")

    # Missing embedded artwork is normal.
    export_result = run(
        ["metaflac", f"--export-picture-to={cover_path}", source_flac],
        label="export cover",
        silent_fail=True,
    )

    if export_result.returncode != 0 or not os.path.exists(cover_path):
        print("No embedded cover art found.")
        return

    identify_cmd = imagemagick["identify"] + [
        "-format", "%wx%h", cover_path
    ]
    identify_result = run(identify_cmd, label="identify cover")
    original_res = identify_result.stdout.strip()

    resize_cmd = imagemagick["convert"] + [
        cover_path,
        "-resize", "640x640>",
        cover_resized_path,
    ]
    resize_result = run(resize_cmd, label="resize cover")
    if resize_result.returncode != 0 or not os.path.exists(cover_resized_path):
        return

    identify_resized_cmd = imagemagick["identify"] + [
        "-format", "%wx%h", cover_resized_path
    ]
    identify_result2 = run(
        identify_resized_cmd,
        label="identify resized cover",
    )
    output_res = identify_result2.stdout.strip()

    print(f"Original Cover          : {original_res}")
    print(f"Output Cover            : {output_res}")

    run(
        ["metaflac", f"--import-picture-from={cover_resized_path}", destination_flac],
        label="import cover",
    )


def copy_tags(source_flac, destination_flac):
    tag_names = get_tag_names(source_flac)
    print(f"Tags found              : {len(tag_names)}")

    for tag_name in tag_names:
        if tag_name == "TIDAL_DATA":
            continue

        values = get_tag_values(source_flac, tag_name)
        for value in values:
            run(
                [
                    "metaflac",
                    f"--set-tag={tag_name}={value}",
                    destination_flac,
                ],
                label=f"set tag {tag_name}",
            )


if __name__ == "__main__":
    # Folder where this script is located
    folder = os.path.dirname(os.path.abspath(__file__))

    imagemagick = check_dependencies()
    if imagemagick is None:
        sys.exit(1)

    converted_folder = os.path.join(folder, "Converted")
    temp_folder = os.path.join(folder, "temp")
    os.makedirs(converted_folder, exist_ok=True)
    os.makedirs(temp_folder, exist_ok=True)

    print("╔══════════════════════════════════════════════╗")
    print("║                                              ║")
    print("║           FLAC BLOCK SIZE CONVERTER          ║")
    print("║                                              ║")
    print("╠══════════════════════════════════════════════╣")
    print("║                                              ║")
    print("║       Converts FLAC audio block sizes        ║")
    print("║         Preserves existing metadata          ║")
    print("║    Resizes cover art to a maximum 640x640    ║")
    print("║       Direct FLAC-to-FLAC conversion         ║")
    print("║                                              ║")
    print("╚══════════════════════════════════════════════╝\n")

    block_size = get_block_size_choice()
    compression_level = get_compression_level_choice()

    print(f"\nBlock size set to: {block_size}")
    print(f"Compression level set to: {compression_level}")

    flac_list = find_flac_files(folder)

    print(f"\nScanning: {folder}")
    print(f"Found {len(flac_list)} .flac file(s):\n")

    total_files = len(flac_list)
    converted_count = 0
    skipped_count = 0
    failed_files = []

    for rel_path, full_path in flac_list:
        print(f"=== {rel_path} ===")

        clear_temp_folder(temp_folder)

        rel_subfolder = os.path.dirname(rel_path)
        dest_folder = os.path.join(converted_folder, rel_subfolder)
        filename_no_ext = os.path.splitext(os.path.basename(full_path))[0]
        dest_flac_path = os.path.join(dest_folder, filename_no_ext + ".flac")

        if os.path.exists(dest_flac_path):
            print("Skipped: file already exists in Converted\n")
            skipped_count += 1
            continue

        FAILED_STEPS.clear()

        print(f"Original Block Size     : {get_block_size(full_path)}")
        print(f"Output Block Size       : {block_size}")
        print(f"Output Compression Level: {compression_level}")

        # Create destination folder before encoding.
        os.makedirs(dest_folder, exist_ok=True)

        # Decode to stdout and encode directly from the pipe (no WAV file).
        if not encode_flac_direct(
            full_path,
            dest_flac_path,
            compression_level,
            block_size,
        ):
            if os.path.exists(dest_flac_path):
                os.remove(dest_flac_path)
            failed_files.append(
                (rel_path, list(FAILED_STEPS) or ["direct FLAC re-encode"])
            )
            print(f"Failed: {rel_path}\n")
            continue

        # Restore resized cover art, if present.
        process_cover(
            full_path,
            temp_folder,
            dest_flac_path,
            imagemagick,
        )

        # Restore tags individually, excluding TIDAL_DATA.
        copy_tags(full_path, dest_flac_path)

        if FAILED_STEPS or not os.path.exists(dest_flac_path):
            if os.path.exists(dest_flac_path):
                os.remove(dest_flac_path)
            failed_files.append(
                (rel_path, list(FAILED_STEPS) or ["conversion"])
            )
            print(f"Failed: {rel_path}\n")
        else:
            converted_count += 1
            print(f"Saved: {os.path.relpath(dest_flac_path, folder)}\n")

    shutil.rmtree(temp_folder, ignore_errors=True)
    print("Temp folder deleted.")

    print("\n===== Summary =====")
    print(f"Total FLAC files found : {total_files}")
    print(f"Converted              : {converted_count}")
    print(f"Skipped (already exist): {skipped_count}")
    print(f"Failed                 : {len(failed_files)}")

    if failed_files:
        print("\nFailed files:")
        for failed_path, steps in failed_files:
            print(
                f"  - {failed_path} "
                f"(failed step(s): {', '.join(steps)})"
            )

    print()
    try:
        input("Press Enter to exit...")
    except EOFError:
        pass
