/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { useEffect } from "@odoo/owl";
import { questionPageOneToManyField } from "@survey/question_page/question_page_one2many_field";

/**
 * Saving a question reloads the parent survey form, which rebuilds the
 * embedded questions list at offset 0. Remember the pager and restore it
 * so adding/editing on page 2+ does not jump back to the first 40/200 rows.
 */
const pagerBySurveyId = new Map();

function pageOffset(index, limit) {
    if (!limit || index < 0) {
        return 0;
    }
    return Math.floor(index / limit) * limit;
}

patch(questionPageOneToManyField.component.prototype, {
    setup() {
        super.setup();

        useEffect(
            () => {
                const list = this.list;
                const surveyId = this.props.record.resId;
                if (!list || !surveyId) {
                    return;
                }
                const saved = pagerBySurveyId.get(surveyId);
                if (saved?.restoring) {
                    return;
                }

                const listReplaced = saved && saved.list !== list;
                if (
                    listReplaced &&
                    saved.offset > 0 &&
                    list.offset === 0 &&
                    list.count > list.limit
                ) {
                    const limit = list.limit || saved.limit || 40;
                    const wasOnLastPage = saved.offset + saved.limit >= saved.count;
                    let offset = wasOnLastPage
                        ? pageOffset(Math.max(list.count - 1, 0), limit)
                        : saved.offset;
                    offset = Math.min(offset, pageOffset(Math.max(list.count - 1, 0), limit));
                    if (offset !== list.offset) {
                        pagerBySurveyId.set(surveyId, { ...saved, list, restoring: true });
                        list.load({ offset, limit }).finally(() => {
                            const current = this.list;
                            pagerBySurveyId.set(surveyId, {
                                offset: current?.offset ?? offset,
                                limit: current?.limit ?? limit,
                                count: current?.count ?? list.count,
                                list: current,
                                restoring: false,
                            });
                        });
                        return;
                    }
                }

                pagerBySurveyId.set(surveyId, {
                    offset: list.offset,
                    limit: list.limit,
                    count: list.count,
                    list,
                    restoring: false,
                });
            },
            () => [this.props.record.resId, this.list, this.list?.offset, this.list?.count]
        );
    },
});
