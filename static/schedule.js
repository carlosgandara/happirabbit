const goalForm = document.querySelector("#new form");
const target = goalForm.elements.targetValue;
function weeklyPreview() {
    const count = goalForm.querySelectorAll("[name=weekday]:checked").length;
    const unit = goalForm.elements.unit.value;
    const timed = unit === "hours";
    target.disabled = unit === "once";
    document.querySelector("#targetRow").hidden = target.disabled;
    const label = count ? "Daily target" : "Target";
    document.querySelector("#targetLabel").textContent = label + (timed ? " in minutes" : "");
    const preview = document.querySelector("#preview");
    if (!count) {
        preview.textContent = "No days selected · Flexible weekly target";
        return;
    }
    if (!target.disabled && (!target.value || !target.validity.valid)) {
        preview.textContent = "Enter a target for each selected day.";
        return;
    }
    const total = target.valueAsNumber * count;
    let result;
    if (timed) {
        const h = Math.floor(total / 60);
        const m = total % 60;
        result = [h && h + " hr", m && m + " min"].filter(Boolean).join(" ");
    } else if (target.disabled) {
        result = count + (count === 1 ? " day" : " days");
    } else {
        result = unit === "dollars" ? "$" + total : total + (unit === "count" ? "" : " " + unit);
    }
    preview.textContent = "Weekly target · " + result;
}
goalForm.addEventListener("input", weeklyPreview);
weeklyPreview();
