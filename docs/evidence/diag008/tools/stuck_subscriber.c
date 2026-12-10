/* DIAG-008 ADDENDUM 01: a file-events subscriber that stops reading.
 *
 * It opens one FSEvents stream on the directory given, with per-file events and no
 * latency, and its callback never returns after the first batch (mode "stuck"), or
 * returns at once (mode "drain"). It prints one line when the stream starts and one
 * for the first batch, then holds until it is killed. It writes no file.
 *
 *   cc -o /tmp/diag008b/stuck_subscriber stuck_subscriber.c -framework CoreServices
 *   /tmp/diag008b/stuck_subscriber <directory> stuck|drain
 *
 * The question it serves: does fseventsd hold events in its own memory for a
 * subscriber that does not take them (the coordinator's hypothesis), on this macOS.
 */
#include <CoreServices/CoreServices.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static int stuck = 1;
static unsigned long batches = 0;
static unsigned long events = 0;
static unsigned long dropped = 0;

static void on_events(ConstFSEventStreamRef stream, void *info, size_t n, void *paths,
                      const FSEventStreamEventFlags flags[], const FSEventStreamEventId ids[]) {
    (void)stream; (void)info; (void)paths; (void)ids;
    batches++;
    events += n;
    for (size_t i = 0; i < n; i++) {
        if (flags[i] & (kFSEventStreamEventFlagUserDropped | kFSEventStreamEventFlagKernelDropped |
                        kFSEventStreamEventFlagMustScanSubDirs)) {
            dropped++;
        }
    }
    if (batches == 1 || batches % 200 == 0) {
        printf("batch %lu: %zu events, %lu in all, %lu flagged dropped or must-scan\n", batches, n, events, dropped);
        fflush(stdout);
    }
    if (stuck) {
        printf("stuck: the callback does not return from here\n");
        fflush(stdout);
        for (;;) {
            pause();
        }
    }
}

int main(int argc, char **argv) {
    if (argc != 3 || (strcmp(argv[2], "stuck") != 0 && strcmp(argv[2], "drain") != 0)) {
        fprintf(stderr, "usage: %s <directory> stuck|drain\n", argv[0]);
        return 2;
    }
    stuck = strcmp(argv[2], "stuck") == 0;
    CFStringRef dir = CFStringCreateWithCString(NULL, argv[1], kCFStringEncodingUTF8);
    if (dir == NULL) {
        fprintf(stderr, "the directory name is not UTF-8: %s\n", argv[1]);
        return 1;
    }
    CFArrayRef dirs = CFArrayCreate(NULL, (const void **)&dir, 1, &kCFTypeArrayCallBacks);
    FSEventStreamRef stream = FSEventStreamCreate(
        NULL, &on_events, NULL, dirs, kFSEventStreamEventIdSinceNow, 0.0,
        kFSEventStreamCreateFlagFileEvents | kFSEventStreamCreateFlagNoDefer);
    if (stream == NULL) {
        fprintf(stderr, "FSEventStreamCreate failed for %s\n", argv[1]);
        return 1;
    }
    dispatch_queue_t queue = dispatch_queue_create("diag008.stuck_subscriber", DISPATCH_QUEUE_SERIAL);
    FSEventStreamSetDispatchQueue(stream, queue);
    if (!FSEventStreamStart(stream)) {
        fprintf(stderr, "FSEventStreamStart failed for %s\n", argv[1]);
        return 1;
    }
    printf("started: pid %d, mode %s, watching %s\n", getpid(), argv[2], argv[1]);
    fflush(stdout);
    dispatch_main();
    return 0;
}
