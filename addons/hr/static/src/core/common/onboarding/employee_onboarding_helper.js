import { user } from "@web/core/user";

export async function getHelperStateGetter(orm) {
    const mainCompanyCount = await orm.searchCount("res.company", [
        ["id", "in", user.context.allowed_company_ids],
        ["name", "=", "My Company"],
    ]);

    const isSampleLoaded = await orm.call("hr.employee", "has_demo_data");
    return new EmployeeOnboardingHelperStateGetter(mainCompanyCount == 1, isSampleLoaded);
}

export class EmployeeOnboardingHelperStateGetter {
    constructor(isOnboarding, isSampleLoaded) {
        this._isOnboarding = isOnboarding;
        this._isSampleLoaded = isSampleLoaded;
    }

    /**
     * @param {Array<String>} employeeNames Names of the displayed employees (after applying search filters)
     * @param {Boolean} isSearching Wether there are active search filters or not
     * @returns {String}: "notOnboarding", "showEmpty", "showLoadSample" or "hide"
     */
    getState(employeeNames, isSearching) {
        if (!this._isOnboarding) {
            return "notOnboarding";
        }

        const employeeNbr = employeeNames.length;
        if (employeeNbr > 1) {
            return "hide";
        }
        if (employeeNbr == 1) {
            const adminCount = employeeNames.filter(
                (employee) => employee == "Administrator"
            ).length;

            if (adminCount == 0 || this._isSampleLoaded || isSearching) {
                return "hide";
            }
            return "showLoadSample";
        }
        if (!this._isSampleLoaded && !isSearching) {
            return "showLoadSample";
        }
        return "showEmpty";
    }
}

export class EmployeeOnboardingHelperState {
    constructor(state) {
        this._state = state;
    }

    get notOnboarding() {
        return this._state == "notOnboarding";
    }

    get showLoadSample() {
        return this._state == "showLoadSample";
    }

    get showEmpty() {
        return this._state == "showEmpty";
    }

    get hideHelper() {
        return this._state == "hide";
    }
}
