/* Show the USB configurations of an iPhone 3G (05ac:1292); with "set", select the one that has the
 * Apple mux interface (255/254/2). macOS usbmuxd does not do it for 2.x in restore mode. If the current configuration cannot be read, nothing is changed. */
#include <libusb-1.0/libusb.h>
#include <stdio.h>
int main(int argc, char **argv) {
    libusb_context *ctx; libusb_device **list; int ret = 2;
    if (libusb_init(&ctx)) return 1;
    ssize_t n = libusb_get_device_list(ctx, &list);
    for (ssize_t i = 0; i < n; i++) {
        struct libusb_device_descriptor d;
        if (libusb_get_device_descriptor(list[i], &d) || d.idVendor != 0x05ac || d.idProduct != 0x1292) continue;
        int mux = -1, cur = 0;
        for (int k = 0; k < d.bNumConfigurations; k++) {
            struct libusb_config_descriptor *c;
            if (libusb_get_config_descriptor(list[i], k, &c)) continue;
            printf("config %d:", c->bConfigurationValue);
            for (int a = 0; a < c->bNumInterfaces; a++) {
                const struct libusb_interface_descriptor *f = &c->interface[a].altsetting[0];
                printf(" [%d/%d/%d]", f->bInterfaceClass, f->bInterfaceSubClass, f->bInterfaceProtocol);
                if (f->bInterfaceClass == 255 && f->bInterfaceSubClass == 254 && f->bInterfaceProtocol == 2) mux = c->bConfigurationValue;
            }
            puts(""); libusb_free_config_descriptor(c);
        }
        libusb_device_handle *h; ret = libusb_open(list[i], &h);
        if (ret) { printf("open: %s\n", libusb_error_name(ret)); break; }
        ret = libusb_get_configuration(h, &cur);
        if (ret) { printf("get configuration: %s\n", libusb_error_name(ret)); libusb_close(h); break; }
        printf("current %d, mux %d\n", cur, mux);
        if (argc > 1 && mux > 0 && mux != cur) { ret = libusb_set_configuration(h, mux); printf("set %d: %s\n", mux, libusb_error_name(ret)); }
        libusb_close(h); break;
    }
    if (ret == 2) puts("no iPhone 3G in normal/restore mode");
    libusb_free_device_list(list, 1); libusb_exit(ctx); return ret;
}
