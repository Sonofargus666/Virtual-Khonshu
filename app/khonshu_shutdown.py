"""Bounded shutdown of the app-owned Moon Shade worker and its IPC queues."""
def stop_pet(process, commands, events, timeout=2.0):
    if process.pid is not None:
        if process.is_alive():
            try:
                commands.put_nowait('quit')
            except (OSError, ValueError):
                pass
        process.join(timeout)
        if process.is_alive():
            process.terminate()
            process.join(timeout)
        if process.is_alive():
            process.kill()
            process.join(timeout)
        if process.is_alive():
            raise RuntimeError('Moon Shade worker did not stop')
    for channel in (commands, events):
        # Do not wait forever for a feeder to flush to a dead consumer.
        channel.cancel_join_thread()
        channel.close()
