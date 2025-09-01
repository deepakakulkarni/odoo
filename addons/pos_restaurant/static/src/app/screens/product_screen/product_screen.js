import { onWillDestroy } from "@odoo/owl";
import { SWITCHSIGN, DECIMAL } from "@point_of_sale/app/components/numpad/numpad";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { useBus } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { useTrackedAsync } from "@point_of_sale/app/hooks/hooks";
import { _t } from "@web/core/l10n/translation";

patch(ProductScreen.prototype, {
    /**
     * @override
     */
    setup() {
        super.setup(...arguments);
        this.state.tableBuffer = "";
        this.state.isValidBuffer = true;
        this.doSubmitOrder = useTrackedAsync(() => this.pos.submitOrder());
        useBus(this.numberBuffer, "buffer-update", ({ detail: value }) => {
            this.checkIsValid(value);
        });

        onWillDestroy(() => {
            this.pos.numpadMode = "quantity";
        });
    },
    get nbrOfChanges() {
        return this.pos.getOrderChanges().nbrOfChanges;
    },
    get swapButton() {
        return this.pos.config.module_pos_restaurant && this.pos.config.preparationCategories.size;
    },
    get displayCategoryCount() {
        return this.pos.categoryCount.slice(0, 3);
    },
    get primaryReviewButton() {
        return (
            this.pos.config.module_pos_restaurant &&
            ((!this.pos.getOrder().isEmpty() && !this.primaryOrderButton) ||
                this.pos.getOrder().isDirectSale)
        );
    },
    get primaryOrderButton() {
        return (
            this.pos.getOrderChanges().nbrOfChanges !== 0 && this.pos.config.module_pos_restaurant
        );
    },
    getNumpadButtons() {
        let buttons = super.getNumpadButtons();
        if (this.pos.numpadMode === "table") {
            const toDisable = ["quantity", "discount", "price", SWITCHSIGN.value, DECIMAL.value];
            buttons = buttons.map((button) => ({
                ...button,
                class: `
                    ${button.class}
                    ${toDisable.includes(button.value) ? "disabled" : ""}
                `,
            }));
        }
        return buttons;
    },
    onNumpadClick(buttonValue) {
        super.onNumpadClick(buttonValue);
    },
    setTable() {
        this.pos.numpadMode = "table";
        this.numberBuffer.reset();
    },
    assignOrder() {
        if (this.state.isValidBuffer) {
            this.pos.searchOrder(this.state.tableBuffer);
            this.numberBuffer.reset();
            this.pos.numpadMode = "quantity";
        }
    },
    checkIsValid(buffer) {
        this.state.tableBuffer = buffer;
        const res = this.pos.findTable(buffer);
        this.state.isValidBuffer = Boolean(res);
    },
    async addProductToOrder(product) {
        const config = this.pos.config;
        const restaurantCourseModel = this.pos.models["restaurant.order.course"];
        const order = this.pos.getOrder();
        const defaultCourse = order.getDefaultCourse();

        if (
            !config.module_pos_restaurant ||
            !config.enable_course_allocation ||
            !defaultCourse.length
        ) {
            return await super.addProductToOrder(product);
        }

        const productCategoryIds = product.parentPosCategIds || [];

        const existingCourseForProduct = order.getExistingCourseForCategories(productCategoryIds);

        const matchingPosCourse = defaultCourse.find((course) =>
            course.matchesCategories(productCategoryIds)
        );

        const selectedCourse = order.getSelectedCourse();
        const isSelectedCourseDefault =
            selectedCourse &&
            defaultCourse.some((course) =>
                (selectedCourse.line_ids[0]?.product_id?.parentPosCategIds || []).some((catId) =>
                    course.categoryIds.includes(catId)
                )
            );

        let createdCourse = null;
        const nextCourseIndex =
            Math.max(...defaultCourse.map((course) => course.normalizedSequence), 0) + 1;
        const genericCourseName = _t("Course ") + nextCourseIndex;

        const assignDefaultCourseToLines = () => {
            const firstLineCategoryIds = order.lines[0]?.product_id?.parentPosCategIds || [];
            const firstLinePosCourse = defaultCourse.find((course) =>
                course.matchesCategories(firstLineCategoryIds)
            );
            if (order.lines.length > 0 && !firstLinePosCourse && !order.hasCourses()) {
                const otherCourse = restaurantCourseModel.create({
                    order_id: order,
                    index: nextCourseIndex,
                    name: genericCourseName,
                });

                order.lines.forEach((line) => (line.course_id = otherCourse));
            }
        };

        if (!existingCourseForProduct && (matchingPosCourse || order.hasCourses())) {
            assignDefaultCourseToLines();

            if (matchingPosCourse) {
                const existingCourseWithSameName = order.findExistingCourse({
                    name: matchingPosCourse.name,
                });

                if (existingCourseWithSameName) {
                    createdCourse = existingCourseWithSameName;
                    order.selectCourse(createdCourse);
                } else {
                    const existingCourseWithSameIndex = order.findExistingCourse({
                        index: matchingPosCourse.normalizedSequence,
                    });

                    createdCourse = restaurantCourseModel.create({
                        order_id: order,
                        index: existingCourseWithSameIndex
                            ? order.getNextCourseIndex()
                            : matchingPosCourse.normalizedSequence,
                        name: matchingPosCourse.name,
                    });

                    order.selectCourse(createdCourse);
                }
            } else if (!matchingPosCourse && !isSelectedCourseDefault) {
                order.selectCourse(selectedCourse);
            } else {
                const existingGenericCourse = order.findExistingCourse({
                    name: genericCourseName,
                });

                if (existingGenericCourse) {
                    createdCourse = existingGenericCourse;
                    order.selectCourse(createdCourse);
                } else {
                    const existingCourseWithSameIndex = order.findExistingCourse({
                        index: nextCourseIndex,
                    });

                    createdCourse = restaurantCourseModel.create({
                        order_id: order,
                        index: existingCourseWithSameIndex
                            ? order.getNextCourseIndex()
                            : nextCourseIndex,
                        name: existingCourseWithSameIndex
                            ? _t("Course ") + order.getNextCourseIndex()
                            : genericCourseName,
                    });

                    order.selectCourse(createdCourse);
                }
            }
        } else if (!matchingPosCourse && !isSelectedCourseDefault) {
            order.selectCourse(selectedCourse);
        } else if (existingCourseForProduct) {
            order.selectCourse(existingCourseForProduct);
        }

        order.recomputeOrderData();

        const initialLineCount = order.getOrderlines().length;

        await super.addProductToOrder(product);

        const finalLineCount = order.getOrderlines().length;

        if (createdCourse && finalLineCount === initialLineCount) {
            createdCourse.delete();
        }
    },
});
